import secrets
from base64 import b64encode
from io import BytesIO

import qrcode
from qrcode.image.svg import SvgPathImage
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.views import LoginView
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import CheckInForm, EventCreationForm, LookupForm, RegistrationForm
from .models import Event, EventPhoto, EventPreference, Registration

staff_required = staff_member_required(login_url="staff-login")


def upcoming_events():
    return Event.objects.filter(status="published", ends_at__gt=timezone.now()).prefetch_related("photos").annotate(
        registered=Count("registrations", distinct=True),
    )


@login_required(login_url="attendee-login")
@never_cache
def event_list(request):
    events = list(upcoming_events().annotate(interested_count=Count("preferences", filter=Q(preferences__interested=True), distinct=True)))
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
    return render(request, "events/react.html", {
        "title": "Event feed", "screen": "feed",
        "props": {"posts": posts, "myEvents": my_events, "attendeeName": request.user.get_username(), "isStaff": request.user.is_staff},
    })


@login_required(login_url="attendee-login")
@require_POST
def event_preference(request, pk):
    field = request.POST.get("field")
    value = request.POST.get("value")
    if field not in {"bookmarked", "interested"} or value not in {"true", "false"}:
        return JsonResponse({"error": "Invalid preference."}, status=400)

    event = get_object_or_404(upcoming_events(), pk=pk)
    with transaction.atomic():
        preference, _ = EventPreference.objects.get_or_create(attendee=request.user, event=event)
        setattr(preference, field, value == "true")
        preference.save(update_fields=[field])
        interested_count = event.preferences.filter(interested=True).count()
    return JsonResponse({
        "bookmarked": preference.bookmarked, "interested": preference.interested,
        "interestedCount": interested_count,
    })


class AttendeeLoginView(LoginView):
    template_name = "events/react.html"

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
    return render(request, "events/react.html", {
        "title": "Create attendee account", "screen": "attendeeSignup",
        "props": {"username": form["username"].value() or "", "errors": dict(form.errors)},
    })



class StaffAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise ValidationError(self.error_messages["invalid_login"], code="invalid_login")


class StaffLoginView(LoginView):
    template_name = "events/react.html"
    authentication_form = StaffAuthenticationForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        featured = upcoming_events().first()
        context.update(title="Staff sign-in", screen="login", props={
            "next": self.get_redirect_url(),
            "username": context["form"]["username"].value() or "",
            "errors": dict(context["form"].errors),
            "featured": event_data(featured) if featured else None,
        })
        return context


def event_data(event):
    return {
        "id": event.pk, "title": event.title, "venue": event.venue, "description": event.description,
        "photoUrls": [photo.image.url for photo in event.photos.all()],
        "startsAt": event.starts_at.isoformat(), "endsAt": event.ends_at.isoformat(),
        "capacity": event.capacity, "status": event.get_status_display(),
        "registered": event.registered, "spots": max(0, event.capacity - event.registered),
    }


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
        return render(request, "events/react.html", {
            "title": event.title, "screen": "eventDetail",
            "props": {"event": event_data(event), "registerUrl": f'{reverse("register")}?event={event.pk}'},
        })
    return render(request, "events/detail.html", {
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
    return render(request, "events/react.html", {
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
    return render(request, "events/lookup.html", {"form": form})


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
    response = render(request, "events/ticket.html", {
        "registration": registration, "event": registration.event,
        "qr": b64encode(output.getvalue()).decode("ascii"),
    })
    response["Cache-Control"] = "private, no-store"
    return response


@staff_required
def staff_events(request):
    events = Event.objects.prefetch_related("photos").annotate(
        registered=Count("registrations", distinct=True),
        checked_in=Count("registrations", filter=Q(registrations__status=Registration.Status.CHECKED_IN)),
    )
    recent = Registration.objects.select_related("event")

    def registration_data(registration):
        return {
            "name": registration.full_name, "event": registration.event.title,
            "code": registration.ticket_code, "registeredAt": registration.registered_at.isoformat(),
            "status": registration.get_status_display(),
            "checkedInAt": registration.checked_in_at.isoformat() if registration.checked_in_at else None,
        }

    return render(request, "events/react.html", {
        "title": "Event operations dashboard", "screen": "dashboard",
        "props": {
            "events": [{
                **event_data(event), "checkedIn": event.checked_in,
                "doorToday": timezone.localdate(event.starts_at) == timezone.localdate(),
                "checkInUrl": reverse("check-in", args=[event.pk]),
                "attendeesUrl": reverse("attendees", args=[event.pk]),
            } for event in events],
            "recent": [registration_data(registration) for registration in recent.order_by("-registered_at", "-pk")[:12]],
            "arrivals": [registration_data(registration) for registration in recent.filter(
                status=Registration.Status.CHECKED_IN, checked_in_at__isnull=False,
            ).order_by("-checked_in_at", "-pk")[:5]],
            "staffName": request.user.get_full_name() or request.user.get_username(),
            "createUrl": reverse("event-create") if request.user.has_perm("events.add_event") else "",
        },
    })


@staff_required
@permission_required("events.add_event", raise_exception=True)
def event_create(request):
    form = EventCreationForm(request.POST, request.FILES) if request.method == "POST" else EventCreationForm()
    if form.is_valid():
        saved_images = []
        try:
            with transaction.atomic():
                event = form.save()
                for image in form.cleaned_data["photos"]:
                    photo = EventPhoto(event=event)
                    extension = image.image.format.lower()
                    photo.image.save(f"{secrets.token_hex(16)}.{extension}", image, save=False)
                    saved_images.append(photo.image)
                    photo.save()
        except Exception:
            for image in saved_images:
                image.delete(save=False)
            raise
        return redirect("staff-events")
    return render(request, "events/event_create.html", {"form": form})


@staff_required
def attendees(request, pk):
    event = get_object_or_404(Event, pk=pk)
    registrations = event.registrations.all()
    term = request.GET.get("q", "").strip()
    return render(request, "events/attendees.html", {
        "event": event, "registered": registrations.count(), "q": term,
        "checked_in": registrations.filter(status=Registration.Status.CHECKED_IN).count(),
        "registrations": registrations.filter(Q(full_name__icontains=term) | Q(ticket_code__icontains=term)),
    })


@staff_required
def check_in(request, pk):
    event = get_object_or_404(Event, pk=pk)
    form = CheckInForm(request.POST if request.method == "POST" else None)
    context = {"event": event, "form": form}
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            registration = event.registrations.select_for_update().filter(ticket_code=form.cleaned_data["ticket_code"]).first()
            if registration is None:
                context.update(result="Invalid ticket", tone="error")
            elif registration.status == Registration.Status.CHECKED_IN:
                context.update(result="Already checked in", tone="warning", first_check_in=registration.checked_in_at)
            elif timezone.localdate(event.starts_at) != timezone.localdate():
                context.update(result="Check-in is only available on the event day.", tone="error")
            else:
                registration.status = Registration.Status.CHECKED_IN
                registration.checked_in_at = timezone.now()
                registration.checked_in_by = request.user
                registration.save(update_fields=["status", "checked_in_at", "checked_in_by"])
                context.update(result="Checked in", tone="success", attendee=registration.full_name)
        context["form"] = CheckInForm()
    return render(request, "events/check_in.html", context)
