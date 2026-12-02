from django import forms
from django.contrib.auth.forms import UserCreationForm

from ..models import Event, EventPhoto
from ..roles import STAFF_ROLES


class CheckInForm(forms.Form):
    ticket_code = forms.CharField(
        max_length=40,
        help_text="Type or paste the code, or scan a ticket with a scanner that types the code.",
        widget=forms.TextInput(attrs={
            "autofocus": True, "autocomplete": "off", "autocapitalize": "characters",
            "spellcheck": "false", "placeholder": "EVT-?",
        }),
    )

    def clean_ticket_code(self):
        return self.cleaned_data["ticket_code"].upper()


class MultiplePhotoInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class EventPhotosField(forms.ImageField):
    def clean(self, data, initial=None):
        files = data or []
        if len(files) > 5:
            raise forms.ValidationError("Attach up to five photos.")
        photos = []
        for file in files:
            if file.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Each photo must be 5 MB or smaller.")
            photo = super().clean(file, initial)
            if photo.image.format not in {"JPEG", "PNG", "WEBP", "GIF"}:
                raise forms.ValidationError("Choose JPEG, PNG, WebP, or GIF photos.")
            photos.append(photo)
        return photos


class EventForm(forms.ModelForm):
    photos = EventPhotosField(
        required=False, label="Event photos (optional)",
        help_text="Attach up to five JPEG, PNG, WebP, or GIF photos, 5 MB each.",
        widget=MultiplePhotoInput(attrs={"accept": "image/jpeg,image/png,image/webp,image/gif"}),
    )

    remove_photos = forms.ModelMultipleChoiceField(queryset=EventPhoto.objects.none(), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.existing_photos = []
        if self.instance.pk:
            photos = self.instance.photos.all()
            self.fields["remove_photos"].queryset = photos
            self.existing_photos = list(photos)

    def clean(self):
        data = super().clean()
        removed = data.get("remove_photos")
        added = data.get("photos", [])
        kept = len(self.existing_photos) - (len(removed) if removed is not None else 0)
        if kept + len(added) > 5:
            self.add_error("photos", "Keep a maximum of five photos per event.")
        return data

    class Meta:
        model = Event
        fields = ("title", "description", "venue", "starts_at", "ends_at", "capacity", "status")
        labels = {"starts_at": "Start date and time", "ends_at": "End date and time"}
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "starts_at": forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}),
            "ends_at": forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}),
        }


class StaffAccountForm(UserCreationForm):
    role = forms.ChoiceField(choices=STAFF_ROLES, initial="Door staff")

    class Meta(UserCreationForm.Meta):
        fields = ("username", "first_name", "role")


class StaffRoleForm(forms.Form):
    role = forms.ChoiceField(choices=STAFF_ROLES)
