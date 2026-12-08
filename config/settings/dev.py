import os

os.environ.setdefault("DJANGO_SECRET_KEY", "dev-insecure-key-do-not-use-in-production")

from .base import *  # noqa: E402,F401,F403
from .env import env_bool  # noqa: E402

DEBUG = env_bool("DJANGO_DEBUG", True)
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
STORAGES["staticfiles"]["BACKEND"] = "django.contrib.staticfiles.storage.StaticFilesStorage"  # noqa: F405
