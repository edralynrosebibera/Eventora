from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from django.contrib.auth import get_user_model
from django.core import mail
from django.db import close_old_connections, connection
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import AuditEntry, Event, Registration
from .roles import DOOR, ORGANIZER, assign_role


def demo_event():
    start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return Event.objects.create(
        title="QR practice", description="Test event", venue="Cebu", capacity=1,
        status="published", starts_at=start, ends_at=start + timedelta(days=1),
    )


def guest_details(event, email, intent="register"):
    return {
        "event": event.pk, "full_name": "Test Guest", "email": email, "mobile": "09171234567", "intent": intent,
    }


class LevelThreeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.event = demo_event()
        cls.organizer = get_user_model().objects.create_user(username="organizer", is_staff=True)
        assign_role(cls.organizer, ORGANIZER)
        cls.door = get_user_model().objects.create_user(username="door", is_staff=True)
        assign_role(cls.door, DOOR)

    def test_door_staff_can_scan_but_cannot_manage_events_staff_or_attendees(self):
        client = Client()
        client.force_login(self.door)
        self.assertRedirects(client.get(reverse("staff-events")), reverse("door-events"))
        self.assertContains(client.get(reverse("door-events")), self.event.title)
        check_in = reverse("check-in", args=[self.event.pk])
        self.assertContains(client.get(check_in), "Open camera")
        for route, args in [
            ("event-create", []), ("event-edit", [self.event.pk]), ("event-delete", [self.event.pk]),
            ("attendees", [self.event.pk]), ("attendees-csv", [self.event.pk]), ("staff-team", []),
            ("staff-audit", []), ("event-feed-preview", []),
        ]:
            self.assertEqual(client.get(reverse(route, args=args)).status_code, 403)
        self.assertEqual(client.get(reverse("admin:index")).status_code, 302)
        client.force_login(self.organizer)
        self.assertEqual(client.get(reverse("event-create")).status_code, 200)
        with self.captureOnCommitCallbacks(execute=True):
            response = client.post(reverse("staff-team"), {
                "username": "new-scanner", "first_name": "New", "role": DOOR,
                "password1": "Coconut-Lake-726!", "password2": "Coconut-Lake-726!",
            })
        self.assertRedirects(response, reverse("staff-team"))
        self.assertTrue(get_user_model().objects.get(username="new-scanner").groups.filter(name=DOOR).exists())
        self.assertContains(client.get(reverse("staff-audit")), "Staff account created")

    @override_settings(EVENTORA_LOOKUP_LIMIT=2, EVENTORA_CHECK_IN_LIMIT=3)
    def test_rate_limits_and_camera_check_in_response(self):
        lookup = reverse("ticket-lookup")
        bad = {"ticket_code": "EVT-000001", "email": "none@example.com"}
        for _ in range(2):
            self.assertContains(self.client.post(lookup, bad), "Ticket not found")
        response = self.client.post(lookup, bad)
        self.assertEqual(response.status_code, 429)
        self.assertGreater(int(response.headers["Retry-After"]), 0)

        self.client.post(reverse("register"), guest_details(self.event, "guest@example.com"))
        registration = self.event.registrations.get()
        self.client.force_login(self.door)
        endpoint = reverse("check-in", args=[self.event.pk])

        def scan(code):
            return self.client.post(endpoint, {"ticket_code": code}, HTTP_ACCEPT="application/json")

        edited = registration.ticket_code[:-1] + ("1" if registration.ticket_code.endswith("0") else "0")
        self.assertEqual(scan(edited).json()["result"], "Invalid ticket")
        outcome = scan(registration.ticket_code).json()
        self.assertEqual((outcome["result"], outcome["attendee"], outcome["checkedIn"]), ("Checked in", "Test Guest", 1))
        repeated = scan(registration.ticket_code).json()
        self.assertEqual(repeated["result"], "Already checked in")
        self.assertTrue(repeated["firstCheckIn"])
        throttled = scan(registration.ticket_code)
        self.assertEqual(throttled.status_code, 429)
        self.assertGreater(int(throttled.headers["Retry-After"]), 0)
        self.assertEqual(AuditEntry.objects.filter(action="Checked in", actor=self.door).count(), 1)

    @override_settings(
        EVENTORA_TICKET_EMAIL_ENABLED=True,
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    )
    def test_ticket_emails_and_promotion_audit(self):
        register = reverse("register")
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(register, guest_details(self.event, "first@example.com"))
            self.client.post(register, guest_details(self.event, "second@example.com", "waitlist"))
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn("Ticket confirmation", mail.outbox[0].subject)
        self.assertEqual(mail.outbox[0].attachments[0][2], "image/png")
        self.assertIn(reverse("ticket-lookup"), mail.outbox[0].body)
        self.assertFalse(mail.outbox[1].attachments)
        first = self.event.registrations.get(email="first@example.com")
        second = self.event.registrations.get(email="second@example.com")
        self.client.force_login(self.organizer)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("staff-registration-cancel", args=[self.event.pk, first.pk]))
            self.client.post(reverse("waitlist-promote", args=[self.event.pk, second.pk]))
        self.assertIn("Waitlist promotion", mail.outbox[-1].subject)
        self.assertEqual(mail.outbox[-1].to, [second.email])
        self.assertIn(second.ticket_code, mail.outbox[-1].body)
        self.assertEqual(mail.outbox[-1].attachments[0][2], "image/png")
        self.assertTrue(AuditEntry.objects.filter(action="Registration cancelled", actor=self.organizer).exists())
        self.assertTrue(AuditEntry.objects.filter(action="Waitlist promoted", actor=self.organizer).exists())


class RaceConditionTests(TransactionTestCase):
    def setUp(self):
        if connection.vendor == "sqlite" and connection.creation.is_in_memory_db(connection.settings_dict["NAME"]):
            self.skipTest("Set EVENTORA_TEST_DB_PATH to run concurrent SQLite writes against a file.")
        self.event = demo_event()

    def simultaneous(self, requests):
        gate = Barrier(len(requests))

        def submit(call):
            close_old_connections()
            try:
                gate.wait(timeout=8)
                return call()
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=len(requests)) as executor:
            return list(executor.map(submit, requests))

    def test_last_spot_goes_to_only_one_registrant(self):
        register = reverse("register")
        responses = self.simultaneous([
            lambda: Client().post(register, guest_details(self.event, "one@example.com")),
            lambda: Client().post(register, guest_details(self.event, "two@example.com")),
        ])
        self.assertCountEqual([response.status_code for response in responses], [302, 200])
        full = next(response for response in responses if response.status_code == 200)
        self.assertContains(full, "This event is full")
        self.assertEqual(self.event.registrations.filter(status=Registration.Status.CONFIRMED).count(), 1)

    def test_two_door_devices_do_not_double_check_in(self):
        registration = self.event.registrations.create(
            full_name="Guest", email="guest@example.com", mobile="09171234567",
            ticket_code="EVT-253A4C05CD41D9889A1FA6EF",
        )
        clients = [Client(), Client()]
        for i, client in enumerate(clients):
            staff = get_user_model().objects.create_user(username=f"door-{i}", is_staff=True)
            client.force_login(staff)
        endpoint = reverse("check-in", args=[self.event.pk])

        def scan(client):
            return client.post(endpoint, {"ticket_code": registration.ticket_code}, HTTP_ACCEPT="application/json")

        responses = self.simultaneous([lambda: scan(clients[0]), lambda: scan(clients[1])])
        self.assertCountEqual([response.json()["result"] for response in responses], ["Checked in", "Already checked in"])
        self.assertEqual(AuditEntry.objects.filter(action="Checked in").count(), 1)
