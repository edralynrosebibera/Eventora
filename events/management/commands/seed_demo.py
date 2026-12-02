import os
from datetime import datetime, time
from secrets import token_hex

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from events.models import Event, Registration
from events.roles import DOOR, ORGANIZER, assign_role, is_organizer


class Command(BaseCommand):
    help = "Create a demo staff account and two Cebu events, including a full event."

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.getenv("DEMO_STAFF_PASSWORD")
        if not password:
            raise CommandError("Set DEMO_STAFF_PASSWORD in .env first.")

        user, created = get_user_model().objects.get_or_create(
            username="demo-staff", defaults={"is_staff": True, "first_name": "Demo staff"},
        )
        if created:
            user.set_password(password)
            user.save()
        if created or is_organizer(user):
            assign_role(user, ORGANIZER)

        door_password = os.getenv("DEMO_DOOR_PASSWORD")
        if door_password:
            door, door_created = get_user_model().objects.get_or_create(
                username="demo-door", defaults={"is_staff": True, "first_name": "Demo door staff"},
            )
            if door_created:
                door.set_password(door_password)
                door.save()
                assign_role(door, DOOR)

        today = timezone.localdate()
        for title, description, venue, starts, ends, capacity in [
            ("Cebu Dev Meetup 2026", "Meet local developers and share what you are building.",
             "Ayala Center Cebu, Function Room 2", time(9), time(23, 59, 59), 30),
            ("Cebu Web Workshop", "A hands-on workshop on building accessible websites.",
             "Cebu IT Park", time(13), time(23, 59, 59), 2),
        ]:
            event, created = Event.objects.get_or_create(title=title, defaults={
                "description": description, "venue": venue,
                "starts_at": timezone.make_aware(datetime.combine(today, starts)),
                "ends_at": timezone.make_aware(datetime.combine(today, ends)),
                "capacity": capacity, "status": "published",
            })
            if created and title == "Cebu Web Workshop":
                for number in range(1, capacity + 1):
                    Registration.objects.create(
                        event=event, full_name=f"Demo Attendee {number}",
                        email=f"attendee{number}@example.com", mobile=f"0917000000{number}",
                        ticket_code="EVT-" + token_hex(12).upper(),
                    )
        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
