from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from events.views import attendee, shared, staff

urlpatterns = [
    path("", attendee.event_list, name="event-list"),
    path("health/", shared.health_check, name="health-check"),
    path("register/", attendee.register, name="register"),
    path("events/<int:pk>/", attendee.event_detail, name="event-detail"),
    path("tickets/find/", attendee.ticket_lookup, name="ticket-lookup"),
    path("tickets/view/", attendee.ticket, name="ticket"),
    path("tickets/<int:pk>/cancel/", attendee.cancel_ticket, name="ticket-cancel"),
    path("staff/login/", staff.StaffLoginView.as_view(), name="staff-login"),
    path("staff/logout/", auth_views.LogoutView.as_view(), name="staff-logout"),
    path("staff/", staff.staff_events, name="staff-events"),
    path("staff/door/", staff.door_events, name="door-events"),
    path("staff/team/", staff.staff_team, name="staff-team"),
    path("staff/team/<int:pk>/role/", staff.change_staff_role, name="staff-role"),
    path("staff/audit/", staff.staff_audit, name="staff-audit"),
    path("staff/events/preview/", staff.event_feed_preview, name="event-feed-preview"),
    path("staff/events/new/", staff.event_create, name="event-create"),
    path("staff/events/<int:pk>/edit/", staff.event_edit, name="event-edit"),
    path("staff/events/<int:pk>/visibility/", staff.event_visibility, name="event-visibility"),
    path("staff/events/<int:pk>/delete/", staff.event_delete, name="event-delete"),
    path("staff/events/<int:pk>/interested/", staff.event_interested, name="event-interested"),
    path("staff/events/<int:pk>/attendees/", staff.attendees, name="attendees"),
    path("staff/events/<int:pk>/check-in/", staff.check_in, name="check-in"),
    path("staff/events/<int:pk>/waitlist/promote/<int:registration_pk>/", staff.promote_waitlist, name="waitlist-promote"),
    path("staff/events/<int:pk>/registrations/<int:registration_pk>/cancel/", staff.cancel_registration, name="staff-registration-cancel"),
    path("staff/events/<int:pk>/registrations/<int:registration_pk>/undo/", staff.undo_check_in, name="check-in-undo"),
    path("staff/events/<int:pk>/attendees.csv", staff.attendees_csv, name="attendees-csv"),
    path("media/event-photos/<str:filename>", attendee.event_photo, name="event-photo"),
    path("admin/", admin.site.urls),
]
