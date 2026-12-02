from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse


class Event(models.Model):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("published", "Published"),
        ("closed", "Closed"),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField()
    venue = models.CharField(max_length=255)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    capacity = models.PositiveIntegerField(
        default=30,
        validators=[MinValueValidator(1)],
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="draft",
    )

    class Meta:
        ordering = ["starts_at"]

    def clean(self):
        super().clean()
        errors = {}
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            errors["ends_at"] = "End time must be after start time."
        if self.pk and self.capacity is not None:
            registered = self.registrations.filter(status__in=Registration.ATTENDING_STATUSES).count()
            if self.capacity < registered:
                errors["capacity"] = "Capacity cannot be lower than the number already registered."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.title
class Registration(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Confirmed"
        CHECKED_IN = "checked_in", "Checked in"
        WAITLISTED = "waitlisted", "Waitlisted"
        CANCELLED = "cancelled", "Cancelled"

    ATTENDING_STATUSES = (Status.CONFIRMED, Status.CHECKED_IN)

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="registrations")
    attendee = models.ForeignKey(
        "auth.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="event_registrations",
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    mobile = models.CharField(max_length=11)
    ticket_code = models.CharField(max_length=40, unique=True, editable=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.CONFIRMED)
    registered_at = models.DateTimeField(auto_now_add=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    checked_in_by = models.ForeignKey(
        "auth.User", on_delete=models.SET_NULL, null=True, blank=True,
    )

    class Meta:
        ordering = ["registered_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                "event", models.functions.Lower("email"),
                condition=~models.Q(status="cancelled"), name="event_active_email_unique",
            ),
        ]


class CheckInUndo(models.Model):
    registration = models.ForeignKey(Registration, on_delete=models.CASCADE, related_name="check_in_undos")
    undone_by = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True)
    undone_at = models.DateTimeField(auto_now_add=True)
    original_checked_in_at = models.DateTimeField(null=True)


class EventPreference(models.Model):
    attendee = models.ForeignKey(
        "auth.User", on_delete=models.CASCADE, related_name="event_preferences",
    )
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="preferences")
    bookmarked = models.BooleanField(default=False)
    interested = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["attendee", "event"], name="unique_attendee_event_preference"),
        ]


class EventPhoto(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="event-photos/")

    class Meta:
        ordering = ["pk"]

    def get_absolute_url(self):
        return reverse("event-photo", args=[self.image.name.rsplit("/", 1)[-1]])


class AuditEntry(models.Model):
    event = models.ForeignKey(Event, on_delete=models.SET_NULL, null=True, blank=True)
    event_title = models.CharField(max_length=200, blank=True)
    actor = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True, blank=True)
    actor_label = models.CharField(max_length=160)
    action = models.CharField(max_length=40)
    details = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]


class RequestThrottle(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    window_start = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)
