import time

from django import forms
from django.conf import settings
from django.core import signing
from django.utils.translation import gettext_lazy as _

from .models import Message

TS_SALT = "contact-form-ts"
TS_MAX_AGE = 24 * 3600


def make_timestamp():
    return signing.dumps({"t": int(time.time())}, salt=TS_SALT)


class ContactForm(forms.ModelForm):
    """Contact form with server-side validation, honeypot and a signed time trap."""

    name = forms.CharField(label=_("Ім’я"), min_length=2, max_length=150,
                           widget=forms.TextInput(attrs={"autocomplete": "name"}))
    email = forms.EmailField(label="E-mail", max_length=254, widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    text = forms.CharField(label=_("Повідомлення"), min_length=10, max_length=5000,
                           widget=forms.Textarea(attrs={"rows": 4}))
    consent = forms.BooleanField(
        required=True, error_messages={"required": _("Потрібна згода на обробку персональних даних.")})
    # Honeypot: invisible to people, bots tend to fill every field.
    website = forms.CharField(required=False, label=_("Не заповнюйте це поле"),
                              widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))
    ts = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Message
        fields = ("name", "email", "type", "text", "consent")
        labels = {"type": _("Тип запиту")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.spam_reason = None
        # No empty «---------» option: the first type is preselected, as in the prototype.
        self.fields["type"].choices = Message.Type.choices
        self.fields["type"].initial = self.initial.get("type", Message.Type.TENDER)
        self.fields["ts"].initial = make_timestamp()
        for name in ("name", "email", "text"):
            self.fields[name].error_messages["required"] = _("Заповніть це поле.")
        self.fields["email"].error_messages["invalid"] = _("Вкажіть коректну адресу e-mail.")

    def clean(self):
        cleaned = super().clean()
        if self.data.get("website"):
            self.spam_reason = "honeypot"
            return cleaned
        try:
            started = signing.loads(self.data.get("ts", ""), salt=TS_SALT, max_age=TS_MAX_AGE)["t"]
        except signing.SignatureExpired:
            # A person who kept the page open for a day: ask to resend, with a fresh timestamp.
            self.data = self.data.copy()
            self.data["ts"] = make_timestamp()
            raise forms.ValidationError(_("Сторінка була відкрита задовго. Будь ласка, надішліть форму ще раз."))
        except (signing.BadSignature, KeyError, TypeError):
            self.spam_reason = "bad-timestamp"
            return cleaned
        if time.time() - started < settings.CONTACT_MIN_FILL_SECONDS:
            self.spam_reason = "too-fast"
        return cleaned

    def full_clean(self):
        super().full_clean()
        # Link each invalid field to its error text for screen readers (aria-invalid is added by Django).
        for name in self.errors:
            if name in self.fields:
                widget = self.fields[name].widget
                error_id = f"{self[name].auto_id}_error"
                described = widget.attrs.get("aria-describedby", "")
                widget.attrs["aria-describedby"] = f"{described} {error_id}".strip()

    @property
    def is_spam(self):
        return self.spam_reason is not None
