import csv
import secrets
from functools import partial

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import permission_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from ..booking import attending, cancel, waitlist
from ..forms.staff import CheckInForm, EventForm, StaffAccountForm, StaffRoleForm
from ..models import AuditEntry, CheckInUndo, Event, EventPhoto, Registration
from ..notifications import send_registration_email
from ..operations import audit, retry_after
from ..roles import DOOR, ORGANIZER, assign_role, door_events_queryset, is_organizer, organizer_required, staff_required
from .shared import event_data, published_event_posts, upcoming_events

class StaffAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise ValidationError(self.error_messages["invalid_login"], code="invalid_login")


class StaffLoginView(LoginView):
    template_name = "events/shared/react.html"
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


@staff_required
@never_cache
def staff_events(request):
    if not is_organizer(request.user):
        return redirect("door-events")
    events = Event.objects.prefetch_related("photos").annotate(
        registered=Count("registrations", filter=Q(registrations__status__in=Registration.ATTENDING_STATUSES), distinct=True),
        confirmed=Count("registrations", filter=Q(registrations__status=Registration.Status.CONFIRMED), distinct=True),
        waitlisted=Count("registrations", filter=Q(registrations__status=Registration.Status.WAITLISTED), distinct=True),
        cancelled=Count("registrations", filter=Q(registrations__status=Registration.Status.CANCELLED), distinct=True),
        checked_in=Count("registrations", filter=Q(registrations__status=Registration.Status.CHECKED_IN), distinct=True),
    )
    now = timezone.now()
    recent = Registration.objects.select_related("event")
    can_edit = request.user.has_perm("events.change_event")
    can_delete = request.user.has_perm("events.delete_event")

    def registration_data(registration):
        return {
            "name": registration.full_name, "event": registration.event.title,
            "code": registration.ticket_code, "registeredAt": registration.registered_at.isoformat(),
            "status": registration.get_status_display(),
            "checkedInAt": registration.checked_in_at.isoformat() if registration.checked_in_at else None,
        }

    return render(request, "events/shared/react.html", {
        "title": "Event operations dashboard", "screen": "dashboard",
        "props": {
            "events": [{
                **event_data(event), "checkedIn": event.checked_in,
                "confirmed": event.confirmed, "waitlisted": event.waitlisted, "cancelled": event.cancelled,
                "noShows": event.confirmed if now >= event.starts_at else None,
                "doorToday": timezone.localdate(event.starts_at) == timezone.localdate(),
                "checkInUrl": reverse("check-in", args=[event.pk]),
                "attendeesUrl": reverse("attendees", args=[event.pk]),
                "registerUrl": (
                    f'{reverse("register")}?event={event.pk}'
                    if event.status == "published" and event.ends_at > now else ""
                ),
                "editUrl": reverse("event-edit", args=[event.pk]) if can_edit else "",
                "hideUrl": reverse("event-visibility", args=[event.pk]) if can_edit else "",
                "visibility": event.status,
                "deleteUrl": reverse("event-delete", args=[event.pk]) if can_delete else "",
            } for event in events],
            "recent": [registration_data(registration) for registration in recent.order_by("-registered_at", "-pk")[:12]],
            "arrivals": [registration_data(registration) for registration in recent.filter(
                status=Registration.Status.CHECKED_IN, checked_in_at__isnull=False,
            ).order_by("-checked_in_at", "-pk")[:5]],
            "staffName": request.user.get_full_name() or request.user.get_username(),
            "auditUrl": reverse("staff-audit"), "teamUrl": reverse("staff-team"),
            "previewUrl": reverse("event-feed-preview"),
            "createUrl": reverse("event-create") if request.user.has_perm("events.add_event") else "",
        },
    })


@organizer_required
@never_cache
@require_GET
def event_feed_preview(request):
    return render(request, "events/shared/react.html", {
        "title": "Public events preview", "screen": "feed",
        "props": {"posts": published_event_posts(), "preview": True},
    })


def delete_photo_after_commit(photo):
    image = photo.image
    transaction.on_commit(partial(image.storage.delete, image.name), robust=True)


def save_event_form(request, pk=None):
    if request.method != "POST":
        event = get_object_or_404(Event, pk=pk) if pk is not None else None
        return render(request, "events/staff/event_create.html", {"form": EventForm(instance=event), "event": event})

    saved_images = []
    try:
        with transaction.atomic():
            event = get_object_or_404(Event.objects.select_for_update(), pk=pk) if pk is not None else None
            form = EventForm(request.POST, request.FILES, instance=event)
            if form.is_valid():
                event = form.save()
                for photo in form.cleaned_data["remove_photos"]:
                    delete_photo_after_commit(photo)
                    photo.delete()
                for image in form.cleaned_data["photos"]:
                    photo = EventPhoto(event=event)
                    extension = image.image.format.lower()
                    photo.image.save(f"{secrets.token_hex(16)}.{extension}", image, save=False)
                    saved_images.append(photo.image)
                    photo.save()
                audit("Event edited" if pk is not None else "Event created", actor=request.user, event=event)
                return redirect("staff-events")
    except Exception:
        for image in saved_images:
            image.delete(save=False)
        raise
    return render(request, "events/staff/event_create.html", {"form": form, "event": event})


@organizer_required
@permission_required("events.add_event", raise_exception=True)
def event_create(request):
    return save_event_form(request)


@organizer_required
@permission_required("events.change_event", raise_exception=True)
def event_edit(request, pk):
    return save_event_form(request, pk)


@organizer_required
@permission_required("events.change_event", raise_exception=True)
@require_POST
def event_visibility(request, pk):
    status = request.POST.get("status")
    if status not in {"draft", "published", "closed"}:
        return HttpResponseBadRequest("Invalid event status.")
    with transaction.atomic():
        event = get_object_or_404(Event.objects.select_for_update(), pk=pk)
        if event.status != "closed" and event.status != status:
            event.status = status
            event.save(update_fields=["status"])
            audit("Event edited", actor=request.user, event=event, details=f"Status set to {event.get_status_display()}.")
    return redirect("staff-events")


@organizer_required
@permission_required("events.delete_event", raise_exception=True)
def event_delete(request, pk):
    if request.method == "POST":
        with transaction.atomic():
            event = get_object_or_404(Event.objects.select_for_update(), pk=pk)
            for photo in event.photos.all():
                delete_photo_after_commit(photo)
            audit("Event deleted", actor=request.user, event=event)
            event.delete()
        return redirect("staff-events")
    event = get_object_or_404(Event, pk=pk)
    return render(request, "events/staff/event_delete.html", {"event": event})


@organizer_required
@require_GET
@never_cache
def event_interested(request, pk):
    event = get_object_or_404(Event, pk=pk)
    reactions = event.preferences.filter(interested=True).select_related("attendee").order_by("attendee__username")
    return render(request, "events/staff/event_interested.html", {"event": event, "reactions": reactions})


@organizer_required
@never_cache
def attendees(request, pk):
    event = get_object_or_404(Event, pk=pk)
    registrations = event.registrations.all()
    term = request.GET.get("q", "").strip()
    return render(request, "events/staff/attendees.html", {
        "event": event, "registered": attending(registrations).count(), "q": term,
        "first_waitlisted": waitlist(event).first(),
        "waitlisted_count": registrations.filter(status=Registration.Status.WAITLISTED).count(),
        "cancelled_count": registrations.filter(status=Registration.Status.CANCELLED).count(),
        "can_promote": event.status == "published" and event.ends_at > timezone.now()
        and attending(registrations).count() < event.capacity,
        "staff_event_choices": Event.objects.only("title", "starts_at"),
        "checked_in": registrations.filter(status=Registration.Status.CHECKED_IN).count(),
        "registrations": registrations.filter(Q(full_name__icontains=term) | Q(ticket_code__icontains=term)),
    })


@staff_required
@never_cache
def check_in(request, pk):
    event = get_object_or_404(Event, pk=pk)
    form = CheckInForm(request.POST if request.method == "POST" else None)
    context = {
        "event": event, "form": form, "door_mode": not is_organizer(request.user),
        "staff_event_choices": Event.objects.only("title", "starts_at"),
    }
    response_status = 200
    retry = 0
    if request.method == "POST":
        retry = retry_after("check-in", request.user.pk, limit=settings.EVENTORA_CHECK_IN_LIMIT, window=60)
    if retry:
        context.update(result="Too many check-in attempts. Please try again shortly.", tone="error")
        response_status = 429
    elif request.method == "POST" and form.is_valid():
        with transaction.atomic():
            event = get_object_or_404(Event.objects.select_for_update(), pk=pk)
            registration = event.registrations.select_for_update().filter(ticket_code=form.cleaned_data["ticket_code"]).first()
            if registration is None:
                context.update(result="Invalid ticket", tone="error")
            elif registration.status == Registration.Status.WAITLISTED:
                context.update(result="On waitlist \u2014 not confirmed", tone="error")
            elif registration.status == Registration.Status.CANCELLED:
                context.update(result="Cancelled", tone="error")
            elif registration.status == Registration.Status.CHECKED_IN:
                context.update(result="Already checked in", tone="warning", first_check_in=registration.checked_in_at)
            elif registration.status != Registration.Status.CONFIRMED:
                context.update(result="Invalid ticket", tone="error")
            elif timezone.localdate(event.starts_at) != timezone.localdate():
                context.update(result="Check-in is only available on the event day.", tone="error")
            else:
                registration.status = Registration.Status.CHECKED_IN
                registration.checked_in_at = timezone.now()
                registration.checked_in_by = request.user
                registration.save(update_fields=["status", "checked_in_at", "checked_in_by"])
                audit("Checked in", actor=request.user, event=event, details=registration.full_name)
                context.update(result="Checked in", tone="success", attendee=registration.full_name)
        context["form"] = CheckInForm()
    context["registered"] = attending(event.registrations).count()
    context["checked_in"] = event.registrations.filter(status=Registration.Status.CHECKED_IN).count()
    if request.method == "POST" and request.headers.get("Accept") == "application/json":
        checked_at = context.get("first_check_in")
        response = JsonResponse({
            "result": context.get("result", "Invalid ticket"), "tone": context.get("tone", "error"),
            "attendee": context.get("attendee", ""),
            "firstCheckIn": csv_time(checked_at),
            "registered": context["registered"], "checkedIn": context["checked_in"],
        }, status=response_status)
    else:
        response = render(request, "events/staff/check_in.html", context, status=response_status)
    if retry:
        response["Retry-After"] = str(retry)
    return response


@organizer_required
@require_POST
def promote_waitlist(request, pk, registration_pk):
    with transaction.atomic():
        event = get_object_or_404(Event.objects.select_for_update(), pk=pk)
        first = waitlist(event).first()
        if first is None or first.pk != registration_pk:
            messages.error(request, "Select the first person on the waitlist.")
        elif event.status != "published" or event.ends_at <= timezone.now():
            messages.error(request, "The event must be open before you can promote someone.")
        elif attending(event.registrations).count() >= event.capacity:
            messages.error(request, "No spots are available yet.")
        else:
            first.status = Registration.Status.CONFIRMED
            first.save(update_fields=["status"])
            audit("Waitlist promoted", actor=request.user, event=event, details=first.full_name)
            lookup_url = request.build_absolute_uri(reverse("ticket-lookup"))
            transaction.on_commit(partial(send_registration_email, first, lookup_url, promoted=True), robust=True)
            messages.success(request, f"{first.full_name} now has a confirmed ticket.")
    return redirect("attendees", pk=pk)


@organizer_required
@require_POST
def cancel_registration(request, pk, registration_pk):
    with transaction.atomic():
        event = get_object_or_404(Event.objects.select_for_update(), pk=pk)
        registration = get_object_or_404(event.registrations, pk=registration_pk)
        was_cancelled = registration.status == Registration.Status.CANCELLED
        if cancel(registration):
            if not was_cancelled:
                audit("Registration cancelled", actor=request.user, event=event, details=registration.full_name)
            messages.success(request, "Registration cancelled.")
        else:
            messages.error(request, "Checked-in registrations cannot be cancelled.")
    return redirect("attendees", pk=pk)


@organizer_required
@require_POST
def undo_check_in(request, pk, registration_pk):
    with transaction.atomic():
        event = get_object_or_404(Event.objects.select_for_update(), pk=pk)
        registration = get_object_or_404(event.registrations, pk=registration_pk)
        if registration.status != Registration.Status.CHECKED_IN:
            messages.error(request, "This registration is not checked in.")
        else:
            CheckInUndo.objects.create(
                registration=registration, undone_by=request.user,
                original_checked_in_at=registration.checked_in_at,
            )
            registration.status = Registration.Status.CONFIRMED
            registration.checked_in_at = None
            registration.checked_in_by = None
            registration.save(update_fields=["status", "checked_in_at", "checked_in_by"])
            audit("Check-in undone", actor=request.user, event=event, details=registration.full_name)
            messages.success(request, f"Check-in undone for {registration.full_name}.")
    return redirect("attendees", pk=pk)


def csv_value(value):
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def csv_time(value):
    return timezone.localtime(value).strftime("%Y-%m-%d %I:%M:%S %p") if value else ""


@organizer_required
@require_GET
@never_cache
def attendees_csv(request, pk):
    event = get_object_or_404(Event, pk=pk)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="event-{event.pk}-attendees.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["Name", "Email", "Mobile", "Ticket code", "Registered at (Cebu)", "Status", "Checked in at (Cebu)"])
    for registration in event.registrations.iterator():
        writer.writerow([
            csv_value(registration.full_name), csv_value(registration.email), registration.mobile,
            registration.ticket_code, csv_time(registration.registered_at),
            registration.get_status_display(), csv_time(registration.checked_in_at),
        ])
    return response


@staff_required
@never_cache
def door_events(request):
    return render(request, "events/staff/door_events.html", {
        "events": door_events_queryset(Event), "door_mode": not is_organizer(request.user),
    })


def team_context(request, form):
    team = get_user_model().objects.filter(is_staff=True).order_by("username")
    return {
        "form": form,
        "team": [
            {"user": user, "role": ORGANIZER if is_organizer(user) else DOOR,
             "editable": not user.is_superuser and user.pk != request.user.pk}
            for user in team
        ],
    }


@organizer_required
@never_cache
def staff_team(request):
    form = StaffAccountForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        with transaction.atomic():
            user = form.save(commit=False)
            user.is_staff = True
            user.save()
            assign_role(user, form.cleaned_data["role"])
            audit("Staff account created", actor=request.user, details=user.get_username())
        messages.success(request, "Staff account created.")
        return redirect("staff-team")
    return render(request, "events/staff/team.html", team_context(request, form))


@organizer_required
@require_POST
def change_staff_role(request, pk):
    form = StaffRoleForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest("Invalid staff role.")
    with transaction.atomic():
        user = get_object_or_404(
            get_user_model().objects.select_for_update().filter(is_staff=True, is_superuser=False).exclude(pk=request.user.pk),
            pk=pk,
        )
        role = form.cleaned_data["role"]
        assign_role(user, role)
        audit("Staff role changed", actor=request.user, details=f"{user.get_username()} set to {role}.")
    messages.success(request, "Staff role updated.")
    return redirect("staff-team")


@organizer_required
@require_GET
@never_cache
def staff_audit(request):
    entries = Paginator(AuditEntry.objects.all(), 50).get_page(request.GET.get("page"))
    return render(request, "events/staff/audit.html", {"entries": entries})
