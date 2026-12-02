import csv
from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import AuditEntry, CheckInUndo, Event, Registration


class LevelTwoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        staff = get_user_model().objects.create_user(username="door-staff", is_staff=True)
        staff.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="events", codename__in=["add_event", "change_event"],
        ))
        cls.staff = staff
        start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
        cls.event = Event.objects.create(
            title="Level 2 meetup", description="Guest meetup", venue="Cebu",
            capacity=1, status="published", starts_at=start, ends_at=start + timedelta(days=1),
        )

    def setUp(self):
        self.door = Client()
        self.door.force_login(self.staff)
        self.check_in = reverse("check-in", args=[self.event.pk])
        self.attendees = reverse("attendees", args=[self.event.pk])

    def register(self, client, name, email, intent="register"):
        return client.post(reverse("register"), {
            "event": self.event.pk, "intent": intent, "full_name": name,
            "email": email, "mobile": "09171234567",
        }, follow=True)

    def scan(self, registration):
        return self.door.post(self.check_in, {"ticket_code": registration.ticket_code})

    def test_waitlist_promotion_cancellation_and_check_in_undo(self):
        holder, first, second = Client(), Client(), Client()
        self.assertContains(self.register(holder, "Ticket Holder", "holder@example.com"), "data:image/svg+xml;base64,")
        self.assertContains(self.register(first, "First Guest", "first@example.com", "waitlist"), "#1 on the waitlist")
        queued_page = self.register(second, "Second Guest", "second@example.com", "waitlist")
        self.assertContains(queued_page, "#2 on the waitlist")
        self.assertNotContains(queued_page, "data:image/svg+xml;base64,")
        original = self.event.registrations.get(email="holder@example.com")
        first_entry = self.event.registrations.get(email="first@example.com")
        second_entry = self.event.registrations.get(email="second@example.com")

        self.assertContains(self.scan(first_entry), "On waitlist \u2014 not confirmed")
        self.assertContains(self.register(Client(), "Duplicate", "FIRST@example.com", "waitlist"), "already registered")
        cancel_url = reverse("ticket-cancel", args=[original.pk])
        self.assertEqual(Client().post(cancel_url).status_code, 404)
        self.assertContains(self.door.get(self.attendees), 'id="cancel-registration-dialog"')
        self.assertRedirects(holder.post(reverse("ticket-lookup"), {
            "ticket_code": original.ticket_code, "email": original.email,
        }), reverse("ticket"))
        self.assertContains(holder.post(cancel_url, follow=True), "Registration cancelled")
        self.assertContains(self.scan(original), "Cancelled")
        public = holder.get(reverse("event-detail", args=[self.event.pk]))
        self.assertEqual(public.context["props"]["event"]["spots"], 1)

        skip = reverse("waitlist-promote", args=[self.event.pk, second_entry.pk])
        self.assertContains(self.door.post(skip, follow=True), "Select the first person on the waitlist")
        promote = reverse("waitlist-promote", args=[self.event.pk, first_entry.pk])
        self.assertContains(self.door.post(promote, follow=True), "First Guest now has a confirmed ticket")
        self.assertContains(second.get(reverse("ticket")), "#1 on the waitlist")
        self.assertContains(first.get(reverse("ticket")), "data:image/svg+xml;base64,")
        response = self.scan(first_entry)
        self.assertContains(response, "First Guest")
        self.assertContains(response, "1 / 1 checked in")
        first_entry.refresh_from_db()
        first_check_in = first_entry.checked_in_at
        self.assertIsNotNone(first_check_in)

        attendee_cancel = reverse("ticket-cancel", args=[first_entry.pk])
        staff_cancel = reverse("staff-registration-cancel", args=[self.event.pk, first_entry.pk])
        for client, path in [(first, attendee_cancel), (self.door, staff_cancel)]:
            self.assertContains(client.post(path, follow=True), "Checked-in registrations cannot be cancelled")
        undo = reverse("check-in-undo", args=[self.event.pk, first_entry.pk])
        self.assertContains(self.door.post(undo, follow=True), "Check-in undone for First Guest")
        first_entry.refresh_from_db()
        self.assertIsNone(first_entry.checked_in_at)
        record = CheckInUndo.objects.get(registration=first_entry)
        self.assertEqual(record.undone_by, self.staff)
        self.assertEqual(record.original_checked_in_at, first_check_in)
        self.assertIsNotNone(record.undone_at)
        self.assertTrue(AuditEntry.objects.filter(action="Check-in undone", actor=self.staff, event=self.event).exists())
        self.assertContains(self.scan(first_entry), "1 / 1 checked in")

    def test_cancelled_email_can_be_reused_and_staff_actions_require_sign_in(self):
        client = Client()
        self.register(client, "Repeat Guest", "repeat@example.com")
        original = self.event.registrations.get()
        cancel = reverse("staff-registration-cancel", args=[self.event.pk, original.pk])
        undo = reverse("check-in-undo", args=[self.event.pk, original.pk])
        promote = reverse("waitlist-promote", args=[self.event.pk, original.pk])
        export = reverse("attendees-csv", args=[self.event.pk])
        for path in (cancel, undo, promote):
            self.assertRedirects(client.post(path), reverse("staff-login") + "?next=" + path)
            self.assertEqual(self.door.get(path).status_code, 405)
        self.assertRedirects(client.get(export), reverse("staff-login") + "?next=" + export)
        self.assertContains(self.door.post(cancel, follow=True), "Registration cancelled")
        self.assertContains(self.register(client, "Repeat Guest", "REPEAT@example.com"), "data:image/svg+xml;base64,")
        self.assertEqual(self.event.registrations.filter(email="repeat@example.com").count(), 2)

    def test_dashboard_counts_and_event_csv(self):
        self.register(Client(), "Confirmed Guest", "confirmed@example.com")
        self.register(Client(), "Queued Guest", "queued@example.com", "waitlist")
        self.register(Client(), "Leaving Guest", "leaving@example.com", "waitlist")
        leaving = self.event.registrations.get(email="leaving@example.com")
        self.door.post(reverse("staff-registration-cancel", args=[self.event.pk, leaving.pk]))

        dashboard = self.door.get(reverse("staff-events")).context["props"]["events"][0]
        self.assertEqual(
            [dashboard[key] for key in ("capacity", "confirmed", "waitlisted", "cancelled", "checkedIn", "noShows")],
            [1, 1, 1, 1, 0, 1],
        )
        attendees = self.door.get(self.attendees).context
        self.assertEqual((attendees["registered"], attendees["checked_in"]), (1, 0))
        self.assertEqual((attendees["waitlisted_count"], attendees["cancelled_count"]), (1, 1))
        response = self.door.get(reverse("attendees-csv", args=[self.event.pk]))
        self.assertIn("attachment", response.headers["Content-Disposition"])
        self.assertTrue(response.content.startswith(b"\xef\xbb\xbf"))
        rows = list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
        self.assertEqual({row["Status"] for row in rows}, {"Confirmed", "Waitlisted", "Cancelled"})
        self.assertTrue(all(row["Mobile"] == "09171234567" for row in rows))

        start = timezone.now() + timedelta(days=1)
        Event.objects.filter(pk=self.event.pk).update(starts_at=start, ends_at=start + timedelta(hours=2))
        dashboard = self.door.get(reverse("staff-events")).context["props"]["events"][0]
        self.assertIsNone(dashboard["noShows"])

    def test_draft_publish_close_and_capacity_validation(self):
        event = self.event
        visibility = reverse("event-visibility", args=[event.pk])
        public = reverse("event-list")
        self.door.post(visibility, {"status": "draft"})
        self.assertNotContains(self.client.get(public), event.title)
        self.door.post(visibility, {"status": "published"})
        self.assertContains(self.client.get(public), event.title)
        self.register(Client(), "Confirmed Guest", "confirmed@example.com")
        self.register(Client(), "Queued Guest", "queued@example.com", "waitlist")
        edit = reverse("event-edit", args=[event.pk])
        fields = {
            "title": event.title, "description": event.description, "venue": event.venue, "status": event.status,
            "starts_at": timezone.localtime(event.starts_at).strftime("%Y-%m-%dT%H:%M"),
            "ends_at": timezone.localtime(event.ends_at).strftime("%Y-%m-%dT%H:%M"),
        }
        self.assertContains(self.door.post(edit, {**fields, "capacity": 0}), "Capacity cannot be lower")
        self.assertRedirects(self.door.post(edit, {**fields, "capacity": 1}), reverse("staff-events"))
        self.door.post(visibility, {"status": "closed"})
        self.assertNotContains(self.client.get(public), event.title)
        self.assertContains(self.register(Client(), "New Guest", "new@example.com"), "Choose an available event")
