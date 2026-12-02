import secrets
from base64 import b64encode
from functools import partial
from io import BytesIO

import qrcode
from qrcode.image.svg import SvgPathImage
from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from ..booking import attending, cancel, waitlist_position
from ..forms.attendee import LookupForm, RegistrationForm
from ..models import Event, EventPhoto, Registration
from ..notifications import send_registration_email
from ..operations import audit, lookup_client_ip, retry_after
from ..roles import is_organizer
from .shared import event_data, upcoming_events


@never_cache
def event_list(request):
    events = list(upcoming_events())
    posts = [{
        **event_data(event),
        "detailsUrl": reverse("event-detail", args=[event.pk]),
    } for event in events]
    return render(request, "events/shared/react.html", {
        "title": "Upcoming events", "screen": "feed", "props": {"posts": posts},
    })


def save_registration(request, event, form, *, join_waitlist=False):
    with transaction.atomic():
        current = Event.objects.select_for_update().filter(pk=event.pk).first()
        if current is None or current.status != "published" or current.ends_at <= timezone.now():
            form.add_error(None, "Registration is closed.")
        elif current.registrations.exclude(status=Registration.Status.CANCELLED).filter(email__iexact=form.cleaned_data["email"]).exists():
            form.add_error("email", "This email is already registered for this event.")
        else:
            event.registered = attending(current.registrations).count()
            event.capacity = current.capacity
            full = event.registered >= event.capacity
            if full and not join_waitlist:
                form.add_error(None, "This event is full. You can join the waitlist.")
            elif join_waitlist and not full:
                form.add_error(None, "A spot is available. Choose Register to claim it.")
            else:
                registration = current.registrations.create(
                    **form.cleaned_data, ticket_code="EVT-" + secrets.token_hex(12).upper(),
                    status=Registration.Status.WAITLISTED if full else Registration.Status.CONFIRMED,
                )
                request.session["ticket_id"] = registration.pk
                lookup_url = request.build_absolute_uri(reverse("ticket-lookup"))
                transaction.on_commit(partial(send_registration_email, registration, lookup_url), robust=True)
                return redirect("ticket")


@never_cache
def event_detail(request, pk):
    event = get_object_or_404(upcoming_events(), pk=pk)
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        response = save_registration(request, event, form)
        if response:
            return response
    if request.method == "GET":
        return render(request, "events/shared/react.html", {
            "title": event.title, "screen": "eventDetail",
            "props": {"event": event_data(event), "registerUrl": f'{reverse("register")}?event={event.pk}'},
        })
    return render(request, "events/attendee/detail.html", {
        "event": event, "form": form, "spots_left": max(0, event.capacity - event.registered),
    })


@never_cache
def register(request):
    event_id = request.POST.get("event") if request.method == "POST" else request.GET.get("event")
    if not event_id and request.method == "GET":
        return redirect("event-list")
    selected = None
    if event_id and event_id.isascii() and event_id.isdecimal() and len(event_id) <= 18:
        selected = upcoming_events().filter(pk=int(event_id)).first()
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    errors = {}
    if request.method == "POST":
        if form.is_valid() and selected:
            response = save_registration(
                request, selected, form, join_waitlist=request.POST.get("intent") == "waitlist",
            )
            if response:
                return response
        if selected is None:
            errors["event"] = ["Choose an available event from the feed."]
    elif selected is None:
        return redirect("event-list")
    return render(request, "events/shared/react.html", {
        "title": "Attendee registration", "screen": "register",
        "props": {
            "event": event_data(selected) if selected else None,
            "detailsUrl": reverse("event-detail", args=[selected.pk]) if selected else "",
            "values": {field: form[field].value() or "" for field in form.fields},
            "errors": {**dict(form.errors), **errors},
        },
    })


@never_cache
def ticket_lookup(request):
    form = LookupForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        retry = retry_after("ticket-lookup", lookup_client_ip(request),
                            limit=settings.EVENTORA_LOOKUP_LIMIT, window=300)
        if retry:
            form.add_error(None, "Too many ticket lookups. Please try again shortly.")
            response = render(request, "events/attendee/lookup.html", {"form": form}, status=429)
            response["Retry-After"] = str(retry)
            return response
        if form.is_valid():
            registration = Registration.objects.filter(
                ticket_code=form.cleaned_data["ticket_code"],
                email__iexact=form.cleaned_data["email"],
            ).first()
            if registration:
                request.session["ticket_id"] = registration.pk
                return redirect("ticket")
        form.add_error(None, "Ticket not found")
    return render(request, "events/attendee/lookup.html", {"form": form})


def ticket(request):
    registration = Registration.objects.select_related("event").filter(
        pk=request.session.get("ticket_id"),
    ).first()
    if registration is None:
        return redirect("ticket-lookup")
    return render_ticket(request, registration)


@require_POST
def cancel_ticket(request, pk):
    if request.session.get("ticket_id") != pk:
        raise Http404
    registration = get_object_or_404(Registration, pk=pk)
    with transaction.atomic():
        event = get_object_or_404(Event.objects.select_for_update(), pk=registration.event_id)
        registration = get_object_or_404(event.registrations, pk=pk)
        was_cancelled = registration.status == Registration.Status.CANCELLED
        if cancel(registration):
            if not was_cancelled:
                audit("Registration cancelled", actor_label=registration.full_name, event=event, details="Attendee cancelled via ticket lookup.")
            messages.success(request, "Registration cancelled.")
        else:
            messages.error(request, "Checked-in registrations cannot be cancelled.")
    return redirect("ticket")


def render_ticket(request, registration):
    qr = None
    if registration.status in Registration.ATTENDING_STATUSES:
        image = qrcode.make(registration.ticket_code, image_factory=SvgPathImage)
        output = BytesIO()
        image.save(output)
        qr = b64encode(output.getvalue()).decode("ascii")
    position = None
    if registration.status == Registration.Status.WAITLISTED:
        position = waitlist_position(registration)
    response = render(request, "events/attendee/ticket.html", {
        "registration": registration, "event": registration.event,
        "qr": qr, "waitlist_position": position,
    })
    response["Cache-Control"] = "private, no-store"
    return response


@require_GET
def event_photo(request, filename):
    photos = EventPhoto.objects.all() if is_organizer(request.user) else EventPhoto.objects.filter(event__status="published")
    photo = get_object_or_404(photos, image=f"event-photos/{filename}")
    try:
        source = photo.image.open("rb")
    except FileNotFoundError as exc:
        raise Http404 from exc
    response = FileResponse(source, filename=filename)
    response["Cache-Control"] = "private, no-store"
    return response
