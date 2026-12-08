"""Contact form rate limits per client IP (see apps.core.ratelimit): accepted submissions, and — with a
higher limit — rejected ones, so a flood of invalid POSTs (each renders the home page) is also cut off."""
from django.conf import settings

from apps.core import ratelimit as rl
from apps.core.ratelimit import client_ip  # noqa: F401  (re-exported for the view and tests)

SCOPE = "contact"
INVALID_SCOPE = "contact-invalid"


def is_limited(ip):
    bucket = rl.ip_bucket(ip)
    return (rl.is_limited(SCOPE, bucket, settings.CONTACT_RATE_LIMIT)
            or rl.is_limited(INVALID_SCOPE, bucket, settings.CONTACT_INVALID_LIMIT))


def hit(ip):
    rl.hit(SCOPE, rl.ip_bucket(ip), settings.CONTACT_RATE_WINDOW)


def hit_invalid(ip):
    rl.hit(INVALID_SCOPE, rl.ip_bucket(ip), settings.CONTACT_RATE_WINDOW)
