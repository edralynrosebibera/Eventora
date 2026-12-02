from ipaddress import ip_address

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import AuditEntry, RequestThrottle


def audit(action, *, actor=None, actor_label="", event=None, details=""):
    AuditEntry.objects.create(
        actor=actor, actor_label=actor_label or actor.get_username(),
        event=event, event_title=event.title if event else "", action=action, details=details,
    )


def lookup_client_ip(request):
    trusted_header = settings.EVENTORA_CLIENT_IP_HEADER
    candidate = request.META.get(trusted_header, "").strip() if trusted_header else ""
    if candidate:
        try:
            return str(ip_address(candidate))
        except ValueError:
            pass
    return request.META.get("REMOTE_ADDR", "unknown")


def retry_after(scope, identity, *, limit, window):
    key = salted_hmac("eventora.throttle", f"{scope}:{identity}", algorithm="sha256").hexdigest()
    with transaction.atomic():
        now = timezone.now()
        entry, _ = RequestThrottle.objects.select_for_update().get_or_create(
            key=key, defaults={"window_start": now},
        )
        elapsed = max(0, (timezone.now() - entry.window_start).total_seconds())
        if elapsed >= window:
            entry.window_start = now
            entry.attempts = 0
        if entry.attempts >= limit:
            return max(1, window - int(elapsed))
        entry.attempts += 1
        entry.save(update_fields=["window_start", "attempts"])
    return 0
