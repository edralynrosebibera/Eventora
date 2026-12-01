import secrets
from base64 import b64encode
from io import BytesIO

import qrcode
from qrcode.image.svg import SvgPathImage
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from ..forms.attendee import LookupForm, RegistrationForm
from ..models import Event, EventPreference, Registration
from .shared import event_data, interest_count, published_events, upcoming_events


@login_required(login_url="attendee-login")
@never_cache
def event_list(request):
    events = list(upcoming_events().annotate(interested_count=interest_count()))
    preferences = {
        preference.event_id: preference
        for preference in request.user.event_preferences.filter(event__in=events)
    }
    posts = []
    for event in events:
        preference = preferences.get(event.pk)
        posts.append({
            **event_data(event),
            "description": event.description,
            "bookmarked": preference.bookmarked if preference else False,
            "interested": preference.interested if preference else False,
            "preferenceUrl": reverse("event-preference", args=[event.pk]),
            "detailsUrl": reverse("event-detail", args=[event.pk]),
            "interestedCount": event.interested_count,
        })
    registrations = request.user.event_registrations.select_related("event").order_by("event__starts_at", "pk")
    my_events = [{
        "id": registration.pk,
        "title": registration.event.title,
        "venue": registration.event.venue,
        "startsAt": registration.event.starts_at.isoformat(),
        "endsAt": registration.event.ends_at.isoformat(),
        "status": registration.get_status_display(),
        "ticketUrl": reverse("my-ticket", args=[registration.pk]),
    } for registration in registrations]
    return render(request, "events/shared/react.html", {
        "title": "Event feed", "screen": "feed",
        "props": {
            "posts": posts, "myEvents": my_events, "attendeeName": request.user.get_username(),
            "isStaff": request.user.is_staff, "interestCountsUrl": reverse("event-interest-counts"),
        },
    })


@login_required(login_url="attendee-login")
@require_GET
@never_cache
def event_interest_counts(request):
    counts = published_events().annotate(total=interest_count()).values_list("pk", "total")
    return JsonResponse({"counts": dict(counts)})


@login_required(login_url="attendee-login")
@require_POST
def event_preference(request, pk):
    field = request.POST.get("field")
    value = request.POST.get("value")
    if field not in {"bookmarked", "interested"} or value not in {"true", "false"}:
        return JsonResponse({"error": "Invalid preference."}, status=400)

    with transaction.atomic():
        event = get_object_or_404(published_events().select_for_update(), pk=pk)
        preference, _ = EventPreference.objects.get_or_create(attendee=request.user, event=event)
        setattr(preference, field, value == "true")
        preference.save(update_fields=[field])
        interested_count = event.preferences.filter(interested=True).count()
    return JsonResponse({
        "bookmarked": preference.bookmarked, "interested": preference.interested,
        "interestedCount": interested_count,
    })


class AttendeeLoginView(LoginView):
    template_name = "events/shared/react.html"

    def get_default_redirect_url(self):
        return reverse("event-list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context["form"]
        context.update(title="Attendee sign-in", screen="attendeeLogin", props={
            "next": self.get_redirect_url(),
            "username": form["username"].value() or "",
            "errors": dict(form.errors),
        })
        return context


@never_cache
def attendee_signup(request):
    if request.user.is_authenticated:
        return redirect("event-list")
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        login(request, form.save())
        return redirect("event-list")
    return render(request, "events/shared/react.html", {
        "title": "Create attendee account", "screen": "attendeeSignup",
        "props": {"username": form["username"].value() or "", "errors": dict(form.errors)},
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
                    attendee=request.user if request.user.is_authenticated else None,
                    **form.cleaned_data, ticket_code="EVT-" + secrets.token_hex(12).upper(),
                )
                request.session["ticket_id"] = registration.pk
                return redirect("ticket")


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



def ticket_lookup(request):
    form = LookupForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if form.is_valid():
            registration = Registration.objects.filter(
                ticket_code=form.cleaned_data["ticket_code"],
                email__iexact=form.cleaned_data["email"],
            ).first()
            if registration:
                if request.user.is_authenticated:
                    Registration.objects.filter(pk=registration.pk, attendee__isnull=True).update(attendee=request.user)
                request.session["ticket_id"] = registration.pk
                return redirect("ticket")
        form.add_error(None, "Ticket not found")
    return render(request, "events/attendee/lookup.html", {"form": form})


@login_required(login_url="attendee-login")
@never_cache
def my_ticket(request, pk):
    registration = get_object_or_404(request.user.event_registrations, pk=pk)
    return render_ticket(request, registration)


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
