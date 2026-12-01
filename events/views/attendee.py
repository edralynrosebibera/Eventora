import secrets
from base64 import b64encode
from io import BytesIO

import qrcode
from qrcode.image.svg import SvgPathImage
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache

from ..forms.attendee import LookupForm, RegistrationForm
from ..models import Event, Registration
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


def save_registration(request, event, form):
    with transaction.atomic():
        current = Event.objects.select_for_update().filter(pk=event.pk).first()
        if current is None or current.status != "published" or current.ends_at <= timezone.now():
            form.add_error(None, "Registration is closed.")
        elif current.registrations.filter(email__iexact=form.cleaned_data["email"]).exists():
            form.add_error("email", "This email is already registered for this event.")
        else:
            event.registered = current.registrations.count()
            event.capacity = current.capacity
            if event.registered >= event.capacity:
                form.add_error(None, "This event is full.")
            else:
                registration = current.registrations.create(
                    **form.cleaned_data, ticket_code="EVT-" + secrets.token_hex(12).upper(),
                )
                request.session["ticket_id"] = registration.pk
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
            response = save_registration(request, selected, form)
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


def render_ticket(request, registration):
    qr = qrcode.make(registration.ticket_code, image_factory=SvgPathImage)
    output = BytesIO()
    qr.save(output)
    response = render(request, "events/attendee/ticket.html", {
        "registration": registration, "event": registration.event,
        "qr": b64encode(output.getvalue()).decode("ascii"),
    })
    response["Cache-Control"] = "private, no-store"
    return response
