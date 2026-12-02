from django.db.models import Count, Q
from django.http import HttpResponse
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from ..models import Event, Registration


@never_cache
@require_safe
def health_check(request):
    return HttpResponse("OK\n", content_type="text/plain")


def published_events():
    return Event.objects.filter(status="published", ends_at__gt=timezone.now())


def upcoming_events():
    return published_events().prefetch_related("photos").annotate(
        registered=Count("registrations", filter=Q(registrations__status__in=Registration.ATTENDING_STATUSES), distinct=True),
    )


def published_event_posts():
    return [
        {**event_data(event), "detailsUrl": reverse("event-detail", args=[event.pk])}
        for event in upcoming_events()
    ]


def event_data(event):
    photo_urls = [photo.get_absolute_url() for photo in event.photos.all()]
    if not photo_urls and event.title == "Cebu Dev Meetup 2026":
        photo_urls.append(static("events/attendee/meetup-cover.png"))

    return {
        "id": event.pk, "title": event.title, "venue": event.venue, "description": event.description,
        "photoUrls": photo_urls,
        "startsAt": event.starts_at.isoformat(), "endsAt": event.ends_at.isoformat(),
        "capacity": event.capacity, "status": event.get_status_display(),
        "registered": event.registered, "spots": max(0, event.capacity - event.registered),
    }
