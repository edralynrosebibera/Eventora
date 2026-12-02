import logging
from io import BytesIO

import qrcode
from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone


logger = logging.getLogger(__name__)


def send_registration_email(registration, lookup_url, *, promoted=False):
    if not settings.EVENTORA_TICKET_EMAIL_ENABLED:
        return
    event = registration.event
    waiting = registration.status == registration.Status.WAITLISTED
    subject = "Waitlist entry" if waiting else ("Waitlist promotion" if promoted else "Ticket confirmation")

    start = timezone.localtime(event.starts_at).strftime("%b %d, %Y at %I:%M %p")
    end = timezone.localtime(event.ends_at).strftime("%b %d, %Y at %I:%M %p")
    body = (
        f"Hi {registration.full_name},\n\n"
        f"{subject} for {event.title}\n"
        f"{start} to {end} (Cebu time)\n"
        f"{event.venue}\n\n"
        f"Your ticket code is {registration.ticket_code}.\n"
        f"Use that code and your registration email to find your entry: {lookup_url}\n"
    )
    if waiting:
        body += "\nYour entry is waitlisted. A confirmed ticket will be available if staff promote it.\n"
    message = EmailMessage(f"{subject} | Eventora", body, to=[registration.email])
    if not waiting:
        output = BytesIO()
        qrcode.make(registration.ticket_code).save(output, format="PNG")
        message.attach("eventora-ticket.png", output.getvalue(), "image/png")
    try:
        message.send()
    except Exception:
        logger.warning("Ticket email failed for registration %s", registration.pk)
