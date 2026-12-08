from pathlib import Path

from django.utils.translation import gettext_lazy as _

from .env import env_bool, env_int, env_list, env_str

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = env_str("DJANGO_SECRET_KEY", required=True)
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1"])
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "modeltranslation",  # must precede django.contrib.admin
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "django_ckeditor_5",
    "django_tasks",
    "django_tasks_db",
    "apps.core",
    "apps.projects",
    "apps.partners",
    "apps.team",
    "apps.news",
    "apps.vacancies",
    "apps.contact",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "apps.core.middleware.SecurityHeadersMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.site_settings",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env_str("POSTGRES_DB", "uap"),
        "USER": env_str("POSTGRES_USER", "uap"),
        "PASSWORD": env_str("POSTGRES_PASSWORD", ""),
        "HOST": env_str("POSTGRES_HOST", "db"),
        "PORT": env_int("POSTGRES_PORT", 5432),
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Sessions are used only by the admin: log staff out after a working day instead of Django's 2 weeks.
SESSION_COOKIE_AGE = env_int("DJANGO_SESSION_AGE", 8 * 3600)  # seconds

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalisation: Ukrainian is primary, English secondary.
LANGUAGE_CODE = "uk"
LANGUAGES = [
    ("uk", _("Українська")),
    ("en", _("English")),
]
LOCALE_PATHS = [BASE_DIR / "locale"]

# django-modeltranslation: Ukrainian is required, English falls back to Ukrainian.
MODELTRANSLATION_DEFAULT_LANGUAGE = "uk"
MODELTRANSLATION_LANGUAGES = ("uk", "en")
MODELTRANSLATION_FALLBACK_LANGUAGES = ("uk",)
MODELTRANSLATION_CUSTOM_FIELDS = ("CKEditor5Field",)  # TextField subclass
USE_I18N = True
TIME_ZONE = "Europe/Kyiv"
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = Path(env_str("MEDIA_ROOT", str(BASE_DIR / "media")))
# Let Django serve /media/ itself (local Docker only; production uses nginx/CDN).
SERVE_MEDIA = env_bool("DJANGO_SERVE_MEDIA", False)
FILE_UPLOAD_PERMISSIONS = 0o644

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# Email
EMAIL_HOST = env_str("EMAIL_HOST", "localhost")
EMAIL_PORT = env_int("EMAIL_PORT", 25)
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", False)
EMAIL_HOST_USER = env_str("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env_str("EMAIL_HOST_PASSWORD", "")
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = env_str("DEFAULT_FROM_EMAIL", "webmaster@localhost")
CONTACT_RECIPIENT = env_str("CONTACT_RECIPIENT", "")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "{levelname} {asctime} {name}: {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "simple"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}

# django-ckeditor-5: compact toolbar, no image uploads inside text.
CKEDITOR_5_USER_LANGUAGE = True
CKEDITOR_5_FILE_UPLOAD_PERMISSION = "staff"
CKEDITOR_5_CONFIGS = {
    "default": {
        "toolbar": {
            "items": [
                "heading", "|", "bold", "italic", "link", "|",
                "bulletedList", "numberedList", "blockQuote", "insertTable", "|",
                "undo", "redo",
            ],
            "shouldNotGroupWhenFull": True,
        },
        "heading": {
            "options": [
                {"model": "paragraph", "title": "Paragraph", "class": "ck-heading_paragraph"},
                {"model": "heading2", "view": "h2", "title": "Heading 2", "class": "ck-heading_heading2"},
                {"model": "heading3", "view": "h3", "title": "Heading 3", "class": "ck-heading_heading3"},
            ]
        },
        "table": {"contentToolbar": ["tableColumn", "tableRow", "mergeTableCells"]},
        "link": {"addTargetToExternalLinks": True},
    },
}

# Shared cache in PostgreSQL (works across gunicorn workers; holds the rate-limit counters).
# MAX_ENTRIES well above Django's default 300: otherwise a flood of distinct keys (many IPs or usernames)
# culls the table and resets the counters, e.g. failed admin logins.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
        "OPTIONS": {"MAX_ENTRIES": 10000},
    }
}

# Contact form anti-spam
CONTACT_RATE_LIMIT = env_int("CONTACT_RATE_LIMIT", 5)            # submissions per window per IP
CONTACT_RATE_WINDOW = env_int("CONTACT_RATE_WINDOW", 600)        # seconds
CONTACT_INVALID_LIMIT = env_int("CONTACT_INVALID_LIMIT", 30)     # rejected (invalid) submissions per window per IP
CONTACT_MIN_FILL_SECONDS = env_int("CONTACT_MIN_FILL_SECONDS", 3)
# Admin login brute-force protection: failed attempts per IP and per username within the window.
ADMIN_LOGIN_LIMIT = env_int("ADMIN_LOGIN_LIMIT", 5)
ADMIN_LOGIN_WINDOW = env_int("ADMIN_LOGIN_WINDOW", 900)          # seconds
# Number of reverse proxies in front of the app whose X-Forwarded-For can be trusted (0 = use REMOTE_ADDR).
TRUSTED_PROXY_COUNT = env_int("DJANGO_TRUSTED_PROXY_COUNT", 0)

# Background tasks (django-tasks backport of Django 6.0 django.tasks): queue in PostgreSQL,
# executed by the separate `worker` service (`manage.py db_worker`).
TASKS = {
    "default": {"BACKEND": env_str("TASKS_BACKEND", "django_tasks_db.DatabaseBackend")},
}

# SEO: public base URL for canonical/Open Graph/sitemap (empty → taken from the request);
# indexing stays off (robots.txt "Disallow: /" + meta noindex) until DJANGO_SEO_INDEX=1 in production.
SITE_URL = env_str("DJANGO_SITE_URL", "").rstrip("/")
SEO_INDEX = env_bool("DJANGO_SEO_INDEX", False)

# Security headers (apps.core.middleware.SecurityHeadersMiddleware). Public pages load only the site's own
# files; the admin (Django admin + CKEditor 5) also needs inline styles and blob:/data: images.
_CSP_COMMON = ("object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'; "
               "font-src 'self'; connect-src 'self'; manifest-src 'self'")
CSP_PUBLIC = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; " + _CSP_COMMON
CSP_ADMIN = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
             "img-src 'self' data: blob:; " + _CSP_COMMON)
# Uploaded files opened directly (same value nginx must set for /media/ in production).
CSP_MEDIA = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
PERMISSIONS_POLICY = ("accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), "
                      "microphone=(), payment=(), usb=()")
