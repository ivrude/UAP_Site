"""Fixed-window rate limit per client IP, stored in the shared (database) cache."""
from django.conf import settings
from django.core.cache import cache


def client_ip(request):
    """Client IP: REMOTE_ADDR, or the address added by the N-th trusted proxy in X-Forwarded-For."""
    proxies = settings.TRUSTED_PROXY_COUNT
    if proxies > 0:
        chain = [p.strip() for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()]
        if len(chain) >= proxies:
            return chain[-proxies]
    return request.META.get("REMOTE_ADDR", "")


def _key(ip):
    return f"contact-rl:{ip}"


def is_limited(ip):
    return (cache.get(_key(ip)) or 0) >= settings.CONTACT_RATE_LIMIT


def hit(ip):
    key = _key(ip)
    if not cache.add(key, 1, timeout=settings.CONTACT_RATE_WINDOW):
        try:
            cache.incr(key)
        except ValueError:  # expired between add() and incr()
            cache.add(key, 1, timeout=settings.CONTACT_RATE_WINDOW)
