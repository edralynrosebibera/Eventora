from django.contrib import admin
from .models import Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = (
        "title", "starts_at", "venue", "capacity", "status"
    )
    list_filter = ("status",)
    search_fields = ("title", "venue")


admin.site.site_header = "Eventora Administration"
admin.site.site_title = "Eventora Admin"