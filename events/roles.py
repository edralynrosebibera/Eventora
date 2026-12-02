from functools import wraps

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.utils import timezone

ORGANIZER = "Organizer"
DOOR = "Door staff"
STAFF_ROLES = [(ORGANIZER, ORGANIZER), (DOOR, DOOR)]
staff_required = staff_member_required(login_url="staff-login")


def is_organizer(user):
    if not user.is_authenticated or not user.is_active or not user.is_staff:
        return False
    if user.is_superuser:
        return True
    groups = set(user.groups.filter(name__in=[ORGANIZER, DOOR]).values_list("name", flat=True))
    return ORGANIZER in groups or (DOOR not in groups and user.has_perm("events.change_event"))


def organizer_required(view):
    @staff_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_organizer(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def assign_role(user, role):
    group, _ = Group.objects.get_or_create(name=role)
    if role == ORGANIZER:
        group.permissions.add(*Permission.objects.filter(
            content_type__app_label="events", content_type__model="event",
            codename__in=["add_event", "view_event", "change_event", "delete_event"],
        ))
    opposite = user.groups.filter(name__in=[ORGANIZER, DOOR]).exclude(pk=group.pk)
    user.groups.remove(*opposite)
    user.groups.add(group)


def door_events_queryset(event_model):
    return event_model.objects.filter(
        status__in=["published", "closed"],
        ends_at__gt=timezone.now(),
    )
