from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Message


class ContactForm(forms.ModelForm):
    """Contact form markup (phase 3). Validation hardening, spam protection and email: phase 4."""

    consent = forms.BooleanField(required=True)

    class Meta:
        model = Message
        fields = ("name", "email", "type", "text", "consent")
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "text": forms.Textarea(attrs={"rows": 4}),
        }
        labels = {
            "name": _("Ім’я"),
            "email": "E-mail",
            "type": _("Тип запиту"),
            "text": _("Повідомлення"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # No empty «---------» option: the first type is preselected, as in the prototype.
        self.fields["type"].choices = Message.Type.choices
        self.fields["type"].initial = self.initial.get("type", Message.Type.TENDER)
