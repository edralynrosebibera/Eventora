from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from events.views import attendee, staff

urlpatterns = [
    path("", attendee.event_list, name="event-list"),
    path("account/login/", attendee.AttendeeLoginView.as_view(), name="attendee-login"),
    path("account/signup/", attendee.attendee_signup, name="attendee-signup"),
    path("events/interest-counts/", attendee.event_interest_counts, name="event-interest-counts"),
    path("events/<int:pk>/preference/", attendee.event_preference, name="event-preference"),
    path("register/", attendee.register, name="register"),
    path("events/<int:pk>/", attendee.event_detail, name="event-detail"),
    path("tickets/find/", attendee.ticket_lookup, name="ticket-lookup"),
    path("tickets/mine/<int:pk>/", attendee.my_ticket, name="my-ticket"),
    path("tickets/view/", attendee.ticket, name="ticket"),
    path("staff/login/", staff.StaffLoginView.as_view(), name="staff-login"),
    path("staff/logout/", auth_views.LogoutView.as_view(), name="staff-logout"),
    path("staff/", staff.staff_events, name="staff-events"),
    path("staff/events/new/", staff.event_create, name="event-create"),
    path("staff/events/<int:pk>/edit/", staff.event_edit, name="event-edit"),
    path("staff/events/<int:pk>/visibility/", staff.event_visibility, name="event-visibility"),
    path("staff/events/<int:pk>/delete/", staff.event_delete, name="event-delete"),
    path("staff/events/<int:pk>/interested/", staff.event_interested, name="event-interested"),
    path("staff/events/<int:pk>/attendees/", staff.attendees, name="attendees"),
    path("staff/events/<int:pk>/check-in/", staff.check_in, name="check-in"),
    path("admin/", admin.site.urls),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
