from .base import *  # noqa: F403

DEBUG = True
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# The manifest storage is only needed after ``collectstatic`` in production.
# Using it while DEBUG is enabled makes Django's admin/static URLs fail unless
# a manifest has been generated locally.
STORAGES = {
    **STORAGES,  # noqa: F405
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}
