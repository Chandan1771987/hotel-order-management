import os
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from .secret import saved_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
TESTING = 'test' in sys.argv[1:2]
DATA_DIR = Path(os.environ.get('DATA_DIR') or BASE_DIR)


def flag(name):
    return os.environ.get(name, '').lower() in ('1', 'true', 'yes')


DEBUG = flag('DJANGO_DEBUG')

SECRET_KEY = os.environ.get('SECRET_KEY')
if not SECRET_KEY:
    if DEBUG or TESTING:
        SECRET_KEY = 'local-development-only'
    elif os.environ.get('DATA_DIR'):
        SECRET_KEY = saved_secret_key(DATA_DIR / 'secret_key')
    else:
        raise ImproperlyConfigured('Set SECRET_KEY or DATA_DIR, or DJANGO_DEBUG=1 for local development.')

ALLOWED_HOSTS = [host.strip() for host in os.environ.get('ALLOWED_HOSTS', '').split(',') if host.strip()]

if flag('BEHIND_HTTPS_PROXY'):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'accounts',
    'hotels',
    'orders',
    'reports',
    'planner',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'hotels.middleware.HotelMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.auth.middleware.LoginRequiredMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'hotel.urls'
WSGI_APPLICATION = 'hotel.wsgi.application'
APPEND_SLASH = False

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
                'hotels.middleware.hotel',
            ],
        },
    },
]

if os.environ.get('RDS_DB_NAME'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': os.environ['RDS_DB_NAME'],
            'USER': os.environ.get('RDS_DB_USERNAME', 'root'),
            'PASSWORD': os.environ.get('RDS_DB_PASSWORD', ''),
            'HOST': os.environ.get('RDS_HOSTNAME') or os.environ.get('DB_SOCKET', ''),
            'PORT': os.environ.get('RDS_PORT', ''),
            'OPTIONS': {'charset': 'utf8mb4', 'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"},
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': DATA_DIR / 'db.sqlite3',
            'OPTIONS': {'timeout': 20, 'transaction_mode': 'IMMEDIATE', 'init_command': 'PRAGMA journal_mode=WAL'},
        }
    }

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

AUTH_USER_MODEL = 'accounts.User'
AUTHENTICATION_BACKENDS = ['accounts.backends.ApprovedUserBackend']
if TESTING:
    PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 6}},
]
PASSWORD_RESET_TIMEOUT = 6 * 60 * 60
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = '/'

LANGUAGE_CODE = 'en'
LANGUAGES = [('en', 'English'), ('es', 'Español'), ('fr', 'Français'), ('hi', 'हिन्दी'), ('ar', 'العربية')]
LOCALE_PATHS = [BASE_DIR / 'locale']
TIME_ZONE = 'UTC'
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
WHITENOISE_USE_FINDERS = True
WHITENOISE_MAX_AGE = 7 * 24 * 60 * 60

MEDIA_URL = '/media/'
MEDIA_ROOT = DATA_DIR / 'media'
PHOTOS_IN_S3 = bool(os.environ.get('AWS_BUCKET'))
if PHOTOS_IN_S3:
    DEFAULT_STORAGE = {
        'BACKEND': 'storages.backends.s3.S3Storage',
        'OPTIONS': {
            'bucket_name': os.environ['AWS_BUCKET'],
            'region_name': os.environ.get('AWS_REGION'),
            'file_overwrite': False,
        },
    }
else:
    DEFAULT_STORAGE = {'BACKEND': 'django.core.files.storage.FileSystemStorage'}
STORAGES = {
    'default': DEFAULT_STORAGE,
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}

DEFAULT_FROM_EMAIL = os.environ.get('MAIL_FROM', 'no-reply@example.com')
if os.environ.get('SMTP_HOST'):
    EMAIL_HOST = os.environ['SMTP_HOST']
    EMAIL_PORT = int(os.environ.get('SMTP_PORT', 587))
    EMAIL_HOST_USER = os.environ.get('SMTP_USERNAME', '')
    EMAIL_HOST_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
    EMAIL_USE_TLS = True
else:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'WARNING'},
}
