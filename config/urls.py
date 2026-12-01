from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from events import views

urlpatterns = [
    path("", views.event_list, name="event-list"),
    path("account/login/", views.AttendeeLoginView.as_view(), name="attendee-login"),
    path("account/signup/", views.attendee_signup, name="attendee-signup"),
    path("events/<int:pk>/preference/", views.event_preference, name="event-preference"),
    path("register/", views.register, name="register"),
    path("events/<int:pk>/", views.event_detail, name="event-detail"),
    path("tickets/find/", views.ticket_lookup, name="ticket-lookup"),
    path("tickets/mine/<int:pk>/", views.my_ticket, name="my-ticket"),
    path("tickets/view/", views.ticket, name="ticket"),
    path("staff/login/", views.StaffLoginView.as_view(), name="staff-login"),
    path("staff/logout/", auth_views.LogoutView.as_view(), name="staff-logout"),
    path("staff/", views.staff_events, name="staff-events"),
    path("staff/events/new/", views.event_create, name="event-create"),
    path("staff/events/<int:pk>/attendees/", views.attendees, name="attendees"),
    path("staff/events/<int:pk>/check-in/", views.check_in, name="check-in"),
    path("admin/", admin.site.urls),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
