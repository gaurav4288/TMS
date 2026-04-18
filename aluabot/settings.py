import json
import os
from pathlib import Path

import environ

ENV = environ.Env()
BASE_DIR = Path(__file__).resolve().parent.parent
environ.Env.read_env(os.path.join(BASE_DIR, ".env"))

REDIS_URL = ENV("REDIS_URL")

SECRET_KEY = ENV("SECRET_KEY")
DEBUG = ENV.bool("DEBUG")
ALLOWED_HOSTS = json.loads(ENV("ALLOWED_HOSTS"))

INSTALLED_APPS = json.loads(ENV("INSTALLED_APPS"))

MIDDLEWARE = json.loads(ENV("MIDDLEWARE"))

ROOT_URLCONF = "aluabot.urls"
LOGIN_REDIRECT_URL = "/frontend"


TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


WSGI_APPLICATION = "aluabot.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": ENV("DATABASE_ENGINE"),
        "NAME": ENV("DATABASE_NAME"),
        "USER": ENV("DATABASE_USER"),
        "PASSWORD": ENV("DATABASE_PASS"),
        "HOST": ENV("DATABASE_HOST"),
        "PORT": ENV("DATABASE_PORT"),
    }
}

REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 10,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]
LANGUAGE_CODE = "en-us"

TIME_ZONE = "Asia/Kolkata"

USE_I18N = True

USE_TZ = True

CRONJOBS = [
    # Every 6 hours
    ("0 */6 * * *", "tender_management_system.cron.check_stage_deadlines"),
]


STATIC_URL = "/static/"
STATIC_ROOT = os.path.join(BASE_DIR, "static")

STATICFILES_DIRS = [
    os.path.join(BASE_DIR, "frontend", "dist"),
]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SESSION_COOKIE_AGE = int(ENV("SESSION_COOKIE_AGE"))

MEDIA_ROOT = os.path.join(BASE_DIR, "media")
MEDIA_URL = "/media/"

# SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
# CSRF_COOKIE_SECURE = True
# SESSION_COOKIE_SECURE = True
INTERNAL_DOCUMENTS_ROOT = ENV("INTERNAL_DOCUMENTS_ROOT")

CSRF_COOKIE_DOMAIN = ENV("CSRF_COOKIE_DOMAIN")
CSRF_COOKIE_SECURE = ENV.bool("CSRF_COOKIE_SECURE")
CSRF_COOKIE_SAMESITE = None

SESSION_COOKIE_DOMAIN = ENV("SESSION_COOKIE_DOMAIN")
SESSION_COOKIE_SECURE = ENV.bool("SESSION_COOKIE_SECURE")
SESSION_COOKIE_SAMESITE = None

CORS_ALLOW_CREDENTIALS = True
INTERNAL_IPS = json.loads(ENV("INTERNAL_IPS"))
CORS_ALLOWED_ORIGINS = json.loads(ENV("CORS_ALLOWED_ORIGINS"))
CSRF_TRUSTED_ORIGINS = json.loads(ENV("CSRF_TRUSTED_ORIGINS"))
