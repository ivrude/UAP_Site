from django.conf import settings


class SecurityHeadersMiddleware:
    """Content-Security-Policy and Permissions-Policy (Django 5.2 has no built-in CSP).

    The public site uses only its own files (no inline scripts or styles), so it gets a strict policy;
    the admin and CKEditor need inline styles and get a looser one. Uploaded files under MEDIA_URL (served by
    Django only when DJANGO_SERVE_MEDIA=1; in production nginx sets the same header) get a sandbox, so an
    SVG or PDF opened directly can run nothing. A header already set by a view wins.
    """

    ADMIN_PREFIXES = ("/admin/", "/ckeditor5/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith(settings.MEDIA_URL):
            policy = settings.CSP_MEDIA
        elif request.path.startswith(self.ADMIN_PREFIXES):
            policy = settings.CSP_ADMIN
        else:
            policy = settings.CSP_PUBLIC
        if policy:
            response.headers.setdefault("Content-Security-Policy", policy)
        if settings.PERMISSIONS_POLICY:
            response.headers.setdefault("Permissions-Policy", settings.PERMISSIONS_POLICY)
        return response
