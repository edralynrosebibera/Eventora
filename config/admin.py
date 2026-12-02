from django.contrib.admin import AdminSite
from django.contrib.admin.apps import AdminConfig


class EventoraAdminSite(AdminSite):
    def has_permission(self, request):
        return super().has_permission(request) and request.user.is_superuser


class EventoraAdminConfig(AdminConfig):
    default_site = "config.admin.EventoraAdminSite"
