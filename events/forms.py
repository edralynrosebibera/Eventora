from django import forms
from django.core.validators import RegexValidator

from .models import Event


class RegistrationForm(forms.Form):
    full_name = forms.CharField(max_length=150, label="Full name")
    email = forms.EmailField(max_length=254)
    mobile = forms.CharField(
        label="Mobile number",
        validators=[RegexValidator(r"\A09[0-9]{9}\Z", "Enter an 11-digit mobile number starting with 09.")],
        widget=forms.TextInput(attrs={"inputmode": "tel", "placeholder": "09171234567"}),
    )

    def clean_email(self):
        return self.cleaned_data["email"].lower()


class LookupForm(forms.Form):
    ticket_code = forms.CharField(max_length=40)
    email = forms.EmailField(max_length=254)

    def clean_ticket_code(self):
        return self.cleaned_data["ticket_code"].upper()


class CheckInForm(forms.Form):
    ticket_code = forms.CharField(
        max_length=40,
        widget=forms.TextInput(attrs={"autofocus": True, "autocomplete": "off"}),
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


class EventCreationForm(forms.ModelForm):
    photos = EventPhotosField(
        required=False, label="Event photos (optional)",
        help_text="Attach up to five JPEG, PNG, WebP, or GIF photos, 5 MB each.",
        widget=MultiplePhotoInput(attrs={"accept": "image/jpeg,image/png,image/webp,image/gif"}),
    )

    class Meta:
        model = Event
        fields = ("title", "description", "venue", "starts_at", "ends_at", "capacity", "status")
        labels = {"starts_at": "Start date and time", "ends_at": "End date and time"}
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "starts_at": forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}),
            "ends_at": forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}),
        }
