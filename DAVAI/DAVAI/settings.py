"""Django settings for the DAVAI project.

Deployment-specific values are read from environment variables so the same
code runs in development and production:

- DJANGO_SECRET_KEY      secret key (falls back to the historical dev key)
- DJANGO_DEBUG           "1" or "true" enables DEBUG (default: off)
- DJANGO_ALLOWED_HOSTS   comma-separated list of allowed hosts
- DJANGO_DB              sqlite file for the default database
                        (default: davaiprod.db.sqlite3 in BASE_DIR)
- DJANGO_OLD_DB          sqlite file for the 'old' database used by the
                        archive view (default: same file as DJANGO_DB)
- DJANGO_STATIC_ROOT     collectstatic target (default: BASE_DIR/staticroot)
- DJANGO_URL_PREFIX      public sub-path the site is mounted under
                        (default: /davai; empty for a root mount)
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _resolve_path(value):
    path = Path(value)
    return path if path.is_absolute() else BASE_DIR / path


SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insuieueeuieauie,a,c,e#jgd37h#r@c*!tvh')

DEBUG = os.environ.get('DJANGO_DEBUG', '').lower() in ('1', 'true', 'yes')

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        'DJANGO_ALLOWED_HOSTS',
        'www-davai.umr-cnrm.fr,www-davai.cnrm.meteo.fr,0.0.0.0,www-ubuntu-davai.umr-cnrm.fr',
    ).split(',')
    if host.strip()
]

DB_NAME = _resolve_path(os.environ.get('DJANGO_DB', 'davaiprod.db.sqlite3'))
OLD_DB_NAME = _resolve_path(os.environ.get('DJANGO_OLD_DB', str(DB_NAME)))

# Public sub-path the site is mounted under (reverse proxy prefix). All
# template links are built from it; empty means the site lives at the root.
URL_PREFIX = os.environ.get('DJANGO_URL_PREFIX', '/davai').rstrip('/')

# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'ciboulai',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'DAVAI.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'ciboulai.context_processors.url_prefix',
            ],
            'libraries': {
                'generic_tags': 'template_tags.custom_tags',
            },
        },
    },
]

WSGI_APPLICATION = 'DAVAI.wsgi.application'


# Database
# https://docs.djangoproject.com/en/4.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': DB_NAME,
    },
    'old': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': OLD_DB_NAME,
    },
}


# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/4.2/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.2/howto/static-files/

STATIC_URL = '/davaistatic/static/'
STATIC_ROOT = _resolve_path(os.environ.get('DJANGO_STATIC_ROOT', 'staticroot'))
STATICFILES_DIRS = (os.path.join(BASE_DIR, 'static'),)


# Default primary key field type
# https://docs.djangoproject.com/en/4.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
