from django.contrib import admin
from .models import Event
from .operations import audit


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = (
        "title", "starts_at", "venue", "capacity", "status"
    )
    list_filter = ("status",)
    search_fields = ("title", "venue")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        audit("Event edited" if change else "Event created", actor=request.user, event=obj)


admin.site.site_header = "Eventora Administration"
admin.site.site_title = "Eventora Admin"