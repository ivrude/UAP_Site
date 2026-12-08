"""Brute-force protection for the admin login: after too many failed attempts from one IP or for one
username, further attempts are refused for a while (the password is not even checked)."""
import logging

from django.conf import settings
from django.contrib.admin.forms import AdminAuthenticationForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from . import ratelimit as rl

logger = logging.getLogger(__name__)


class ThrottledAdminAuthenticationForm(AdminAuthenticationForm):
    error_messages = {
        **AdminAuthenticationForm.error_messages,
        "throttled": _("Забагато невдалих спроб входу. Спробуйте, будь ласка, через %(minutes)s хв."),
    }

    def clean(self):
        ip = rl.client_ip(self.request) if self.request else ""
        bucket = rl.ip_bucket(ip)
        username = (self.cleaned_data.get("username") or "").strip().lower()
        limit, window = settings.ADMIN_LOGIN_LIMIT, settings.ADMIN_LOGIN_WINDOW
        if rl.is_limited("login-ip", bucket, limit) or (username and rl.is_limited("login-user", username, limit)):
            logger.warning("Admin login throttled (ip=%s)", ip)
            raise ValidationError(self.error_messages["throttled"], code="throttled",
                                  params={"minutes": max(1, window // 60)})
        try:
            cleaned = super().clean()
        except ValidationError as e:
            if e.code == "invalid_login":  # wrong password; "inactive"/not staff don't count
                rl.hit("login-ip", bucket, window)
                if username:
                    rl.hit("login-user", username, window)
            raise
        rl.reset("login-user", username)
        return cleaned
