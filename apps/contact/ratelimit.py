"""Contact form rate limit per client IP (see apps.core.ratelimit)."""
from django.conf import settings

from apps.core import ratelimit as rl
from apps.core.ratelimit import client_ip  # noqa: F401  (re-exported for the view and tests)

SCOPE = "contact"


def is_limited(ip):
    return rl.is_limited(SCOPE, ip, settings.CONTACT_RATE_LIMIT)


def hit(ip):
    rl.hit(SCOPE, ip, settings.CONTACT_RATE_WINDOW)
