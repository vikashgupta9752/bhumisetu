"""
Django settings for BhoomiSetu - Real-Time National Land Acquisition & Management System.
Configured with SQLite for local academic development and PostgreSQL-ready via environment variables.
"""

import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
from django.contrib.messages import constants as messages

BASE_DIR = Path(__file__).resolve().parent.parent

# Production-ready security settings
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-local-development-only-key'
)

IS_VERCEL = bool(os.environ.get('VERCEL'))

_default_debug = 'False' if (os.environ.get('RENDER_EXTERNAL_HOSTNAME') or IS_VERCEL) else 'True'
DEBUG = os.environ.get('DJANGO_DEBUG', _default_debug).lower() in (
    'true', '1', 'yes'
)

ALLOWED_HOSTS = ['127.0.0.1', 'localhost']

# Automatically allow the Render service hostname
RENDER_HOST = os.environ.get('RENDER_EXTERNAL_HOSTNAME')

if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)

# Automatically allow Vercel hostnames
VERCEL_URL = os.environ.get('VERCEL_URL')
VERCEL_PROD_URL = os.environ.get('VERCEL_PROJECT_PRODUCTION_URL')
if IS_VERCEL:
    ALLOWED_HOSTS.append('.vercel.app')
for _vercel_host in (VERCEL_URL, VERCEL_PROD_URL):
    if _vercel_host and _vercel_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_vercel_host)

# Also allow manually configured hosts
ALLOWED_HOSTS.extend([
    host.strip()
    for host in os.environ.get(
        'DJANGO_ALLOWED_HOSTS', ''
    ).split(',')
    if host.strip()
])


CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        'CSRF_TRUSTED_ORIGINS', ''
    ).split(',')
    if origin.strip()
]

if RENDER_HOST:
    CSRF_TRUSTED_ORIGINS.append(
        f'https://{RENDER_HOST}'
    )

if IS_VERCEL:
    CSRF_TRUSTED_ORIGINS.append('https://*.vercel.app')
for _vercel_host in (VERCEL_URL, VERCEL_PROD_URL):
    if _vercel_host:
        _origin = f'https://{_vercel_host}'
        if _origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(_origin)
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # BhoomiSetu Modular Apps
    'accounts.apps.AccountsConfig',
    'projects.apps.ProjectsConfig',
    'land_records.apps.LandRecordsConfig',
    'applications.apps.ApplicationsConfig',
    'compensation.apps.CompensationConfig',
    'grievances.apps.GrievancesConfig',
    'notifications.apps.NotificationsConfig',
    'dashboard.apps.DashboardConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'notifications.context_processors.unread_notifications',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database: PostgreSQL via DB_ENGINE/DATABASE_URL/POSTGRES_URL; SQLite fallback (/tmp on Vercel)
_database_url = os.environ.get('DATABASE_URL') or os.environ.get('POSTGRES_URL')
if os.environ.get('DB_ENGINE', '').lower() == 'postgresql':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('DB_NAME', 'bhoomisetu_db'),
            'USER': os.environ.get('DB_USER', 'postgres'),
            'PASSWORD': os.environ.get('DB_PASSWORD', ''),
            'HOST': os.environ.get('DB_HOST', 'localhost'),
            'PORT': os.environ.get('DB_PORT', '5432'),
        }
    }
elif _database_url and _database_url.startswith(('postgres://', 'postgresql://')):
    _parsed_db = urlparse(_database_url)
    _db_options = {}
    _query_params = parse_qs(_parsed_db.query)
    if 'sslmode' in _query_params:
        _db_options['sslmode'] = _query_params['sslmode'][0]
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': _parsed_db.path.lstrip('/'),
            'USER': unquote(_parsed_db.username or ''),
            'PASSWORD': unquote(_parsed_db.password or ''),
            'HOST': _parsed_db.hostname or 'localhost',
            'PORT': str(_parsed_db.port or 5432),
            'OPTIONS': _db_options,
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': Path('/tmp/db.sqlite3') if IS_VERCEL else (BASE_DIR / 'db.sqlite3'),
        }
    }

AUTH_USER_MODEL = 'accounts.CustomUser'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = Path('/tmp/media') if IS_VERCEL else (BASE_DIR / 'media')

if IS_VERCEL and DATABASES['default']['ENGINE'] == 'django.db.backends.sqlite3':
    SESSION_ENGINE = 'django.contrib.sessions.backends.signed_cookies'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'dashboard:home'
LOGOUT_REDIRECT_URL = 'accounts:login'

# Bootstrap 5 compatible message tags
MESSAGE_TAGS = {
    messages.DEBUG: 'secondary',
    messages.INFO: 'info',
    messages.SUCCESS: 'success',
    messages.WARNING: 'warning',
    messages.ERROR: 'danger',
}

# File Upload Constraints (5 MB)
MAX_UPLOAD_SIZE_MB = 5
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
ALLOWED_DOCUMENT_EXTENSIONS = ['.pdf', '.png', '.jpg', '.jpeg', '.doc', '.docx']

# Security defaults
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = os.environ.get('SECURE_SSL_REDIRECT', 'False').lower() == 'true'

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}
