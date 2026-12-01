from django import forms
from django.core.validators import RegexValidator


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
