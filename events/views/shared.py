from django.db.models import Count, Q
from django.utils import timezone

from ..models import Event, Registration


def published_events():
    return Event.objects.filter(status="published", ends_at__gt=timezone.now())


def interest_count():
    return Count("preferences", filter=Q(preferences__interested=True), distinct=True)


def upcoming_events():
    return published_events().prefetch_related("photos").annotate(
        registered=Count("registrations", filter=Q(registrations__status__in=Registration.ATTENDING_STATUSES), distinct=True),
    )


def event_data(event):
    return {
        "id": event.pk, "title": event.title, "venue": event.venue, "description": event.description,
        "photoUrls": [photo.image.url for photo in event.photos.all()],
        "startsAt": event.starts_at.isoformat(), "endsAt": event.ends_at.isoformat(),
        "capacity": event.capacity, "status": event.get_status_display(),
        "registered": event.registered, "spots": max(0, event.capacity - event.registered),
    }
