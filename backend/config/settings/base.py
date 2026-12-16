
from datetime import timedelta
from pathlib import Path

import dj_database_url
from decouple import Csv, config


# ============================================================
# BASE CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config(
    "SECRET_KEY",
    default="unsafe-dev-secret-key-change-me-please-use-env-in-production-0123456789",
)

DEBUG = config("DEBUG", default=False, cast=bool)

ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS",
    default="localhost,127.0.0.1,backend",
    cast=Csv(),
)


# ============================================================
# INSTALLED APPLICATIONS
# ============================================================

INSTALLED_APPS = [
    # Django applications
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party applications
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "drf_spectacular",

    # Local applications
    "accounts",
    "tickets",
    "comments",
    "notifications",
    "dashboard",
]


# ============================================================
# MIDDLEWARE
# ============================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",

    # Static file serving
    "whitenoise.middleware.WhiteNoiseMiddleware",

    # CORS
    "corsheaders.middleware.CorsMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# ============================================================
# URL AND WSGI CONFIGURATION
# ============================================================

ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"


# ============================================================
# TEMPLATES
# ============================================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# ============================================================
# DATABASE CONFIGURATION
# Supports DATABASE_URL and individual PostgreSQL variables
# ============================================================

DATABASE_URL = config("DATABASE_URL", default="")

if DATABASE_URL:

    db_config = dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=600,
    )

    if db_config.get("ENGINE", "").endswith("postgresql"):

        DB_SSL_REQUIRE = config(
            "DB_SSL_REQUIRE",
            default=False,
            cast=bool,
        )

        db_config["OPTIONS"] = {
            "sslmode": "require" if DB_SSL_REQUIRE else "prefer"
        }

    DATABASES = {
        "default": db_config
    }

else:

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": config(
                "DB_NAME",
                default="it_service_desk",
            ),
            "USER": config(
                "DB_USER",
                default="postgres",
            ),
            "PASSWORD": config(
                "DB_PASSWORD",
                default="postgres",
            ),
            "HOST": config(
                "DB_HOST",
                default="localhost",
            ),
            "PORT": config(
                "DB_PORT",
                default="5432",
            ),
            "CONN_MAX_AGE": 600,
        }
    }


# ============================================================
# PASSWORD VALIDATION
# ============================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"
    },
]


# ============================================================
# INTERNATIONALIZATION
# ============================================================

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# ============================================================
# STATIC FILE CONFIGURATION
# ============================================================

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}


# ============================================================
# DEFAULT PRIMARY KEY
# ============================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ============================================================
# CUSTOM USER MODEL
# ============================================================

AUTH_USER_MODEL = "accounts.CustomUser"


# ============================================================
# DJANGO REST FRAMEWORK CONFIGURATION
# ============================================================

REST_FRAMEWORK = {

    "DEFAULT_AUTHENTICATION_CLASSES": (
        "accounts.authentication.DeactivatedAwareJWTAuthentication",
    ),

    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),

    "DEFAULT_PAGINATION_CLASS": (
        "config.pagination.StandardResultsSetPagination"
    ),

    "PAGE_SIZE": 10,

    "DEFAULT_SCHEMA_CLASS": (
        "drf_spectacular.openapi.AutoSchema"
    ),

    "DEFAULT_FILTER_BACKENDS": [
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],

    "EXCEPTION_HANDLER": (
        "config.exceptions.custom_exception_handler"
    ),

    # API throttling
    "DEFAULT_THROTTLE_RATES": {
        "login": config(
            "LOGIN_THROTTLE_RATE",
            default="30/min",
        ),
        "register": config(
            "REGISTER_THROTTLE_RATE",
            default="10/hour",
        ),
        "token": config(
            "TOKEN_THROTTLE_RATE",
            default="60/min",
        ),
        "refresh": config(
            "REFRESH_THROTTLE_RATE",
            default="120/min",
        ),
        "logout": config(
            "LOGOUT_THROTTLE_RATE",
            default="60/min",
        ),
    },
}


# ============================================================
# JWT AUTHENTICATION CONFIGURATION
# ============================================================

SIMPLE_JWT = {

    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=config(
            "ACCESS_TOKEN_MINUTES",
            default=60,
            cast=int,
        )
    ),

    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=config(
            "REFRESH_TOKEN_DAYS",
            default=7,
            cast=int,
        )
    ),

    "ROTATE_REFRESH_TOKENS": True,

    "BLACKLIST_AFTER_ROTATION": True,

    "AUTH_HEADER_TYPES": ("Bearer",),

    "USER_AUTHENTICATION_RULE": (
        "accounts.authentication.user_authentication_rule"
    ),

    "CHECK_REVOKE_TOKEN": True,
}


# ============================================================
# CORS CONFIGURATION
# Supports Docker frontend and local Vite development
# ============================================================

CORS_ALLOWED_ORIGINS = config(
    "CORS_ALLOWED_ORIGINS",
    default=(
        "http://localhost:3000,"
        "http://127.0.0.1:3000,"
        "http://localhost:5173,"
        "http://127.0.0.1:5173"
    ),
    cast=Csv(),
)

CORS_ALLOW_CREDENTIALS = True


# ============================================================
# CSRF CONFIGURATION
# ============================================================

CSRF_TRUSTED_ORIGINS = config(
    "CSRF_TRUSTED_ORIGINS",
    default=(
        "http://localhost:3000,"
        "http://127.0.0.1:3000,"
        "http://localhost:5173,"
        "http://127.0.0.1:5173"
    ),
    cast=Csv(),
)


# ============================================================
# API DOCUMENTATION
# ============================================================

SPECTACULAR_SETTINGS = {

    "TITLE": "IT Service Desk API",

    "DESCRIPTION": (
        "IT Service Desk & Ticket Management System API"
    ),

    "VERSION": "1.0.0",
}


# ============================================================
# PRODUCTION SECURITY SETTINGS
# ============================================================

if not DEBUG:

    SECURE_CONTENT_TYPE_NOSNIFF = True

    X_FRAME_OPTIONS = "DENY"

    SESSION_COOKIE_SECURE = config(
        "SESSION_COOKIE_SECURE",
        default=False,
        cast=bool,
    )

    CSRF_COOKIE_SECURE = config(
        "CSRF_COOKIE_SECURE",
        default=False,
        cast=bool,
    )

    SECURE_PROXY_SSL_HEADER = (
        "HTTP_X_FORWARDED_PROTO",
        "https",
    )
