from django.db.models import Q

from .models import Registration


def attending(registrations):
    return registrations.filter(status__in=Registration.ATTENDING_STATUSES)


def waitlist(event):
    return event.registrations.filter(status=Registration.Status.WAITLISTED).order_by("registered_at", "pk")


def waitlist_position(registration):
    earlier = Q(registered_at__lt=registration.registered_at) | Q(
        registered_at=registration.registered_at, pk__lt=registration.pk,
    )
    return waitlist(registration.event).filter(earlier).count() + 1


def cancel(registration):
    if registration.status == Registration.Status.CHECKED_IN:
        return False
    if registration.status != Registration.Status.CANCELLED:
        registration.status = Registration.Status.CANCELLED
        registration.save(update_fields=["status"])
    return True
