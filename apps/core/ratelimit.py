"""Fixed-window counters per key (client IP, login…), stored in the shared (database) cache,
so every gunicorn worker sees the same numbers."""
import hashlib
import ipaddress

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


def ip_bucket(ip):
    """What a per-IP limit counts: the IPv4 address, or the /64 network for IPv6 (one subscriber usually gets
    a whole /64 and could otherwise rotate addresses within it)."""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    if addr.version == 6:
        if addr.ipv4_mapped:
            return str(addr.ipv4_mapped)
        return str(ipaddress.ip_network(f"{addr}/64", strict=False))
    return str(addr)


def _key(scope, ident):
    # Hashed: cache keys must be short and safe whatever the visitor sent (e.g. a long username).
    return f"rl:{scope}:{hashlib.sha256(str(ident).encode()).hexdigest()[:32]}"


def count(scope, ident):
    return cache.get(_key(scope, ident)) or 0


def is_limited(scope, ident, limit):
    return count(scope, ident) >= limit


def hit(scope, ident, window):
    key = _key(scope, ident)
    if not cache.add(key, 1, timeout=window):
        try:
            cache.incr(key)
        except ValueError:  # expired between add() and incr()
            cache.add(key, 1, timeout=window)


def reset(scope, ident):
    cache.delete(_key(scope, ident))
