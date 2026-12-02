from io import BytesIO, StringIO
from tempfile import TemporaryDirectory
from unittest.mock import patch
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from PIL import Image

from .models import Event, Registration


class LevelOneTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
        cls.event = Event.objects.create(
            title="Cebu Dev Meetup 2026", venue="Ayala Center Cebu", description="Developer meetup",
            starts_at=start, ends_at=start + timedelta(days=1), capacity=2, status="published",
        )
        cls.other = Event.objects.create(
            title="Cebu Web Workshop", venue="Cebu IT Park", description="Web workshop",
            starts_at=start, ends_at=start + timedelta(days=1), capacity=1, status="published",
        )
        cls.staff = get_user_model().objects.create_user(username="staff", is_staff=True)
        cls.staff.groups.add(Group.objects.create(name="Organizer"))
        cls.details = {"full_name": "Alex Reyes", "email": "alex@example.com", "mobile": "09171234567"}

    def register(self, event=None, **overrides):
        return self.client.post(reverse("event-detail", args=[(event or self.event).pk]), {
            **self.details, **overrides,
        }, follow=True)

    def test_registration_ticket_and_lookup(self):
        response = self.register()
        registration = Registration.objects.get()
        self.assertContains(response, registration.ticket_code)
        self.assertContains(response, "data:image/svg+xml;base64,")
        self.assertContains(response, "Alex Reyes")
        self.assertContains(response, 'id="cancel-registration-dialog"')
        self.assertContains(response, reverse("ticket-cancel", args=[registration.pk]))
        self.assertContains(self.client.get(reverse("ticket")), registration.ticket_code)
        visitor = Client()
        lookup = reverse("ticket-lookup")
        self.assertRedirects(visitor.get(reverse("ticket")), lookup)
        for code, email in [("EVT-UNKNOWN", registration.email), (registration.ticket_code, "wrong@example.com")]:
            response = visitor.post(lookup, {"ticket_code": code, "email": email})
            self.assertContains(response, "Ticket not found")
            self.assertNotContains(response, "Alex Reyes")
        response = visitor.post(
            lookup, {"ticket_code": registration.ticket_code, "email": registration.email}, follow=True,
        )
        self.assertContains(response, "Alex Reyes")

    def test_validation_and_capacity(self):
        response = self.register(email="bad-email", mobile="0917123456")
        self.assertContains(response, "Enter a valid email address.")
        self.assertContains(response, "Enter an 11-digit mobile number")
        self.assertEqual(Registration.objects.count(), 0)
        self.register(self.other)
        response = self.client.get(reverse("event-detail", args=[self.other.pk]))
        self.assertEqual(response.context["props"]["event"]["spots"], 0)
        self.assertContains(self.register(self.other, email="new@example.com"), "Full")
        self.register()
        self.assertContains(self.register(email="ALEX@example.com"), "already registered")
        self.assertEqual(Registration.objects.count(), 2)

    def test_staff_auth_check_in_and_totals(self):
        self.register()
        self.register(self.other)
        registration = self.event.registrations.get()
        other_ticket = self.other.registrations.get().ticket_code
        check_in = reverse("check-in", args=[self.event.pk])
        attendees = reverse("attendees", args=[self.event.pk])
        for path in (reverse("staff-events"), check_in, attendees):
            self.assertRedirects(self.client.get(path), reverse("staff-login") + "?next=" + path)
        attendee = get_user_model().objects.create_user(username="attendee")
        self.client.force_login(attendee)
        self.assertEqual(self.client.get(attendees).status_code, 302)
        self.client.force_login(self.staff)
        check_in_page = self.client.get(check_in)
        self.assertContains(check_in_page, "Choose event")
        self.assertNotContains(check_in_page, "Event feed")
        self.assertContains(check_in_page, reverse("check-in", args=[self.other.pk]))
        self.assertContains(check_in_page, "data-camera-notification")
        self.assertContains(self.client.get(attendees), "Not checked in")
        for code in ("EVT-000001", other_ticket):
            invalid = self.client.post(check_in, {"ticket_code": code})
            self.assertContains(invalid, "Invalid ticket")
            self.assertContains(invalid, 'class="result narrow error"')
        response = self.client.post(check_in, {"ticket_code": registration.ticket_code})
        self.assertContains(response, 'class="result narrow success"')
        self.assertContains(response, "Alex Reyes")
        self.assertContains(response, "data-next-manual-attendee")
        registration.refresh_from_db()
        original_time = registration.checked_in_at
        self.assertEqual(registration.checked_in_by, self.staff)
        response = self.client.post(check_in, {"ticket_code": registration.ticket_code})
        self.assertContains(response, "Already checked in")
        self.assertContains(response, 'class="result narrow warning"')
        self.assertContains(response, timezone.localtime(original_time).strftime("%I:%M:%S %p").lstrip("0"))
        registration.refresh_from_db()
        self.assertEqual(registration.checked_in_at, original_time)
        response = self.client.get(attendees, {"q": "Reyes"})
        self.assertContains(response, "1 / 2")
        self.assertContains(response, "1 / 1")
        self.assertContains(response, registration.ticket_code)
        self.assertContains(response, registration.email)
        self.assertContains(response, registration.mobile)
        self.assertContains(self.client.get(attendees, {"q": registration.ticket_code.lower()}), registration.full_name)
        self.assertContains(self.client.get(attendees, {"q": other_ticket}), "No matching registrations.")

    def test_check_in_requires_event_day(self):
        self.register()
        registration = self.event.registrations.get()
        Event.objects.filter(pk=self.event.pk).update(
            starts_at=self.event.starts_at + timedelta(days=1),
            ends_at=self.event.ends_at + timedelta(days=1),
        )
        self.client.force_login(self.staff)
        response = self.client.post(reverse("check-in", args=[self.event.pk]), {
            "ticket_code": registration.ticket_code,
        })
        self.assertContains(response, "only available on the event day")
        registration.refresh_from_db()
        self.assertIsNone(registration.checked_in_at)

    def test_react_registration_uses_existing_ticket_flow(self):
        url = reverse("register")
        self.assertRedirects(self.client.get(url), reverse("event-list"), fetch_redirect_response=False)
        screen = self.client.get(url, {"event": self.event.pk})
        self.assertContains(screen, 'data-screen="register"')
        self.assertEqual(screen.context["props"]["event"]["id"], self.event.pk)
        response = self.client.post(url, {**self.details, "event": "99999"})
        self.assertContains(response, "Choose an available event from the feed.")
        response = self.client.post(url, {**self.details, "event": self.event.pk})
        self.assertRedirects(response, reverse("ticket"))
        response = self.client.post(url, {**self.details, "event": self.event.pk})
        self.assertContains(response, "already registered")

    def test_react_staff_login_and_dashboard(self):
        self.staff.set_password("example-test-password")
        self.staff.save()
        self.register()
        event_dates = [
            ("Tomorrow's closed event", "closed", self.event.starts_at + timedelta(days=1)),
            ("Unpublished meetup", "draft", self.event.starts_at + timedelta(days=1)),
            ("Past meetup", "published", self.event.starts_at - timedelta(days=2)),
        ]
        additional_events = {
            title: Event.objects.create(
                title=title, venue="Cebu", description="Test event", capacity=5,
                starts_at=start, ends_at=start + timedelta(hours=2), status=status,
            )
            for title, status, start in event_dates
        }
        login = reverse("staff-login")
        dashboard = reverse("staff-events")
        self.assertContains(self.client.get(login), 'data-screen="login"')
        self.assertContains(self.client.post(login, {
            "username": self.staff.username, "password": "wrong-password",
        }), "Please enter a correct")
        self.assertRedirects(self.client.post(login, {
            "username": self.staff.username, "password": "example-test-password", "next": dashboard,
        }), dashboard)
        response = self.client.get(dashboard)
        self.assertContains(response, 'data-screen="dashboard"')
        events = response.context["props"]["events"]
        event = next(event for event in events if event["id"] == self.event.pk)
        self.assertEqual(event["registered"], 1)
        self.assertEqual(event["checkedIn"], 0)
        self.assertNotIn("interestedUrl", event)
        self.assertTrue(all("registerUrl" not in item for item in events))
        self.assertContains(response, f'href="{reverse("event-feed-preview")}"')
        self.assertEqual(
            {item["id"] for item in events if item["doorAvailable"]},
            {self.event.pk, self.other.pk, additional_events["Tomorrow's closed event"].pk},
        )
        self.assertTrue(event["doorToday"])
        self.assertNotContains(self.client.get(reverse("ticket")), "Back to staff dashboard")
        self.assertEqual(response.context["props"]["recent"][0]["name"], "Alex Reyes")

    def test_staff_sidebar_marks_the_current_page_or_section(self):
        self.staff.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="events", codename__in=["add_event", "change_event"],
        ))
        self.client.force_login(self.staff)
        dashboard = reverse("staff-events")
        for url, target, current in [
            (dashboard, f"{dashboard}#overview", "location"),
            (reverse("staff-team"), reverse("staff-team"), "page"),
            (reverse("staff-audit"), reverse("staff-audit"), "page"),
            (reverse("event-create"), reverse("event-create"), "page"),
            (reverse("event-edit", args=[self.event.pk]), f"{dashboard}#events", "location"),
            (reverse("check-in", args=[self.event.pk]), f"{dashboard}#check-in", "location"),
            (reverse("attendees", args=[self.event.pk]), f"{dashboard}#attendees", "location"),
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                sidebar = response.content.decode().split('<nav aria-label="Staff workspace">')[1].split("</nav>")[0]
                self.assertEqual(sidebar.count("aria-current="), 1)
                self.assertRegex(sidebar, f'href="{target}"[^>]* aria-current="{current}"')

    def test_public_event_list_shows_upcoming_events_and_remaining_capacity(self):
        ended = Event.objects.create(
            title="Past meetup", venue="Cebu", description="Past event",
            starts_at=timezone.now() - timedelta(days=2),
            ends_at=timezone.now() - timedelta(days=1), capacity=10, status="published",
        )
        draft = Event.objects.create(
            title="Hidden meetup", venue="Cebu", description="Draft event",
            starts_at=self.event.starts_at, ends_at=self.event.ends_at, capacity=10, status="draft",
        )
        self.register(self.other)
        response = Client().get(reverse("event-list"))
        posts = {post["id"]: post for post in response.context["props"]["posts"]}
        self.assertEqual(posts[self.event.pk]["spots"], self.event.capacity)
        self.assertEqual(posts[self.other.pk]["spots"], 0)
        self.assertNotIn(ended.pk, posts)
        self.assertNotIn(draft.pk, posts)
        self.assertContains(response, reverse("event-detail", args=[self.event.pk]))
        self.assertNotContains(response, "/account/login/")
        preview_url = reverse("event-feed-preview")
        self.assertRedirects(Client().get(preview_url), reverse("staff-login") + "?next=" + preview_url)
        self.client.force_login(self.staff)
        staff_feed = self.client.get(reverse("event-list"))
        self.assertFalse(staff_feed.context["props"].get("preview"))
        self.assertNotContains(staff_feed, "data-staff-session")
        preview = self.client.get(preview_url)
        self.assertTrue(preview.context["props"]["preview"])
        self.assertEqual(preview.context["props"]["posts"], response.context["props"]["posts"])
        lookup = self.client.get(reverse("ticket-lookup"))
        self.assertNotContains(lookup, reverse("staff-login"))
        self.assertNotContains(lookup, "Back to staff dashboard")

    def test_seeded_staff_login_and_attendee_access_boundary(self):
        password = "test-only-demo-password"
        with patch.dict("os.environ", {"DEMO_STAFF_PASSWORD": password}):
            call_command("seed_demo", stdout=StringIO())
        demo = get_user_model().objects.get(username="demo-staff")
        self.assertTrue(demo.is_staff)
        self.assertNotEqual(demo.password, password)
        self.assertTrue(demo.check_password(password))

        login = reverse("staff-login")
        dashboard = reverse("staff-events")
        check_in = reverse("check-in", args=[self.event.pk])
        attendee = get_user_model().objects.create_user(username="regular-guest", password=password)
        self.assertContains(self.client.post(login, {
            "username": attendee.username, "password": password,
        }), "Please enter a correct")
        self.client.force_login(attendee)
        for path in (dashboard, reverse("attendees", args=[self.event.pk]), check_in):
            self.assertRedirects(self.client.get(path), login + "?next=" + path)
        self.assertRedirects(self.client.post(check_in, {
            "ticket_code": "EVT-000001",
        }), login + "?next=" + check_in)
        self.client.logout()

        self.assertRedirects(self.client.post(login, {
            "username": demo.username, "password": password,
        }), dashboard)

    def test_staff_create_event_form_requires_permission_and_valid_dates(self):
        url = reverse("event-create")
        dashboard = reverse("staff-events")
        self.assertRedirects(self.client.get(url), reverse("staff-login") + "?next=" + url)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.staff.user_permissions.add(Permission.objects.get(
            content_type__app_label="events", codename="add_event",
        ))
        self.assertContains(self.client.get(dashboard), url)
        create_page = self.client.get(url)
        self.assertContains(create_page, 'type="datetime-local"')
        self.assertNotContains(create_page, "Event feed")
        start = timezone.localtime() + timedelta(days=1)
        details = {
            "title": "Staff-created meetup", "venue": "Cebu IT Park", "description": "Tech talks",
            "starts_at": start.strftime("%Y-%m-%dT%H:%M"), "capacity": 15, "status": "published",
        }
        response = self.client.post(url, {**details, "ends_at": details["starts_at"]})
        self.assertContains(response, "End time must be after start time.")
        self.assertNotContains(response, "Event feed")
        self.assertFalse(Event.objects.filter(title=details["title"]).exists())
        details["ends_at"] = (start + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M")
        self.assertRedirects(self.client.post(url, details), dashboard)
        self.assertTrue(Event.objects.filter(title=details["title"], status="published").exists())

    def test_staff_creates_event_with_optional_photos_and_enforces_limit(self):
        self.staff.user_permissions.add(Permission.objects.get(
            content_type__app_label="events", codename="add_event",
        ))
        self.client.force_login(self.staff)
        create = reverse("event-create")
        self.assertContains(self.client.get(create), "multiple")
        start = timezone.localtime() + timedelta(days=1)
        data = {
            "title": "Meetup with photos", "description": "Meet local developers",
            "venue": "Cebu IT Park", "starts_at": start.strftime("%Y-%m-%dT%H:%M"),
            "ends_at": (start + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
            "capacity": 20, "status": "published",
        }
        buffer = BytesIO()
        Image.new("RGB", (2, 2), "green").save(buffer, format="PNG")

        def photos(count):
            return [
                SimpleUploadedFile(f"photo-{index}.png", buffer.getvalue(), content_type="image/png")
                for index in range(count)
            ]

        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            response = self.client.post(create, {**data, "photos": photos(6)})
            self.assertContains(response, "Attach up to five photos.")
            self.assertFalse(Event.objects.filter(title=data["title"]).exists())
            self.assertRedirects(self.client.post(create, {**data, "photos": photos(2)}), reverse("staff-events"))
            event = Event.objects.get(title=data["title"])
            images = list(event.photos.all())
            self.assertEqual(len(images), 2)
            for photo in images:
                self.assertTrue(photo.image.storage.exists(photo.image.name))
            urls = [photo.get_absolute_url() for photo in images]
            feed = self.client.get(reverse("event-list"))
            post = next(post for post in feed.context["props"]["posts"] if post["id"] == event.pk)
            self.assertEqual(post["photoUrls"], urls)
            registration = self.client.get(reverse("register"), {"event": event.pk})
            self.assertEqual(registration.context["props"]["event"]["photoUrls"], urls)
            visitor = Client()
            response = visitor.get(urls[0])
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b"".join(response.streaming_content), buffer.getvalue())
            event.status = "draft"
            event.save(update_fields=["status"])
            self.assertEqual(visitor.get(urls[0]).status_code, 404)
            response = self.client.get(urls[0])
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b"".join(response.streaming_content), buffer.getvalue())
            images[0].image.storage.delete(images[0].image.name)
            self.assertEqual(self.client.get(urls[0]).status_code, 404)

    def test_staff_can_replace_saved_photos_up_to_the_total_limit(self):
        self.staff.user_permissions.add(Permission.objects.get(
            content_type__app_label="events", codename="change_event",
        ))
        self.client.force_login(self.staff)
        edit = reverse("event-edit", args=[self.event.pk])
        dashboard = reverse("staff-events")
        event = self.event
        data = {
            "title": "Updated meetup", "description": event.description, "venue": event.venue,
            "starts_at": timezone.localtime(event.starts_at).strftime("%Y-%m-%dT%H:%M"),
            "ends_at": timezone.localtime(event.ends_at).strftime("%Y-%m-%dT%H:%M"),
            "capacity": event.capacity, "status": event.status,
        }
        buffer = BytesIO()
        Image.new("RGB", (2, 2), "green").save(buffer, format="PNG")

        def photo():
            return SimpleUploadedFile("event.png", buffer.getvalue(), content_type="image/png")

        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            self.assertRedirects(self.client.post(edit, {**data, "photos": [photo() for _ in range(5)]}), dashboard)
            original = event.photos.first()
            page = self.client.get(edit)
            self.assertContains(page, "Add photo")
            self.assertContains(page, 'name="remove_photos"')
            response = self.client.post(edit, {**data, "photos": [photo()]})
            self.assertContains(response, "Keep a maximum of five photos per event.")
            self.assertEqual(event.photos.count(), 5)
            with self.captureOnCommitCallbacks(execute=True):
                self.assertRedirects(self.client.post(edit, {
                    **data, "photos": [photo()], "remove_photos": [original.pk],
                }), dashboard)
            self.assertEqual(event.photos.count(), 5)
            self.assertFalse(event.photos.filter(pk=original.pk).exists())
            self.assertFalse(original.image.storage.exists(original.image.name))

    def test_staff_event_visibility_and_delete_are_permission_protected(self):
        edit = reverse("event-edit", args=[self.event.pk])
        visibility = reverse("event-visibility", args=[self.event.pk])
        delete = reverse("event-delete", args=[self.event.pk])
        dashboard = reverse("staff-events")
        attendee = get_user_model().objects.create_user(username="event-guest")
        self.client.force_login(attendee)
        for url in (edit, visibility, delete):
            self.assertRedirects(self.client.post(url), reverse("staff-login") + "?next=" + url)
        self.client.force_login(self.staff)
        for url in (edit, visibility, delete):
            self.assertEqual(self.client.post(url).status_code, 403)

        self.staff.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="events", codename__in=["change_event", "delete_event"],
        ))
        response = self.client.get(dashboard)
        for url in (edit, visibility, delete):
            self.assertContains(response, url)
        self.assertEqual(self.client.get(visibility).status_code, 405)
        self.assertRedirects(self.client.post(visibility, {"status": "draft"}), dashboard)
        self.assertNotContains(self.client.get(reverse("event-list")), self.event.title)
        self.assertRedirects(self.client.post(visibility, {"status": "published"}), dashboard)
        self.assertContains(self.client.get(reverse("event-list")), self.event.title)

        self.register()
        self.assertContains(self.client.get(delete), "permanently removes")
        self.assertTrue(Event.objects.filter(pk=self.event.pk).exists())
        self.assertRedirects(self.client.post(delete), dashboard)
        self.assertFalse(Event.objects.filter(pk=self.event.pk).exists())
        self.assertFalse(Registration.objects.filter(event_id=self.event.pk).exists())

    def test_existing_reactions_are_visible_only_to_staff(self):
        attendee = get_user_model().objects.create_user(username="past-reactor")
        self.event.preferences.create(attendee=attendee, interested=True)
        details = reverse("event-interested", args=[self.event.pk])
        self.assertNotContains(self.client.get(reverse("event-list")), attendee.username)
        self.assertRedirects(self.client.get(details), reverse("staff-login") + "?next=" + details)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(details), attendee.username)

    def test_same_browser_can_register_another_attendee_when_seats_remain(self):
        register = reverse("register")
        registration_url = reverse("ticket")
        data = {**self.details, "event": self.event.pk}
        self.assertRedirects(self.client.post(register, data), registration_url)
        detail = self.client.get(reverse("event-detail", args=[self.event.pk]))
        self.assertEqual(detail.context["props"]["event"]["spots"], 1)
        self.assertNotContains(detail, "registeredTicketUrl")
        another = {**data, "full_name": "Jamie Cruz", "email": "jamie@example.com"}
        self.assertRedirects(self.client.post(register, another), registration_url)
        self.assertEqual(self.event.registrations.count(), 2)
        full = self.client.get(reverse("event-detail", args=[self.event.pk]))
        self.assertEqual(full.context["props"]["event"]["spots"], 0)
