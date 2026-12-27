import os
from pathlib import Path
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

MEDIA_URL = '/media/'
MEDIA_ROOT = Path(os.getenv('MEDIA_ROOT', BASE_DIR / 'media'))
# Le handler de log 'cron_file' est configure ci-dessous : le repertoire doit exister
# avant l'initialisation de Django (notamment sur Render ou /app/media est ephemerem).
os.makedirs(MEDIA_ROOT / 'cron_logs', exist_ok=True)

DEBUG = os.getenv('DEBUG', 'False').strip().lower() in ('true', '1', 'yes')
ENABLE_SQL_LOGGING = os.getenv('ENABLE_SQL_LOGGING', '').strip().lower() in {'1', 'true', 'yes', 'on'}

# Aucune cle de developpement integratee en dur : en production la cle doit venir
# de l'environnement (Render, Docker secret, etc.).
SECRET_KEY = (os.getenv('SECRET_KEY') or '').strip()
if not SECRET_KEY:
    if DEBUG or os.getenv('DJANGO_SETTINGS_MODULE', '').endswith('settings_test'):
        SECRET_KEY = 'django-insecure-local-development-only-change-me'
    else:
        raise ImproperlyConfigured(
            'SECRET_KEY must be set in the environment for production deployments.'
        )

_allowed_hosts_env = os.getenv('ALLOWED_HOSTS', '')
ALLOWED_HOSTS = [h.strip() for h in _allowed_hosts_env.split(',') if h.strip()] or ['localhost', '127.0.0.1']
_render_host = os.getenv('RENDER_EXTERNAL_HOSTNAME', '').strip()
if _render_host and _render_host not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(_render_host)

# Origines autorisees pour CORS/CSRF : toujours explicites en production.
_frontend_url = (os.getenv('FRONTEND_URL') or '').strip().rstrip('/')
CORS_ALLOWED_ORIGINS = [
    o.strip().rstrip('/')
    for o in os.getenv('CORS_ALLOWED_ORIGINS', '').split(',')
    if o.strip()
]
if _frontend_url and _frontend_url not in CORS_ALLOWED_ORIGINS:
    CORS_ALLOWED_ORIGINS.append(_frontend_url)
if DEBUG and not CORS_ALLOWED_ORIGINS:
    CORS_ALLOWED_ORIGINS = [
        'http://localhost:8080',
        'http://localhost:8081',
        'http://127.0.0.1:8080',
        'http://127.0.0.1:8081',
    ]

CSRF_TRUSTED_ORIGINS = [
    o.strip().rstrip('/')
    for o in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',')
    if o.strip()
]
for origin in CORS_ALLOWED_ORIGINS:
    if origin.startswith('https://') and origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(origin)
if _render_host:
    host_origin = f'https://{_render_host}'
    if host_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(host_origin)
    # Render terminates TLS at the edge; trust its forwarded protocol header.
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_crontab',
    'rest_framework',
    'django_filters',
    'corsheaders',
    'drf_yasg',
    'utilisateur',
    'security',
    'donnees',
    'stock',
    'equipement',
    'maintenance',
    'tasks',
    'exportData',
    'importData',
    'smart_hospital',
    'chatbot',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',  # Doit être en premier
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    # 'django.middleware.csrf.CsrfViewMiddleware',  # Désactivé
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'utilisateur.middleware.CurrentUserMiddleware',
    'gimao.middleware.ApiTokenMiddleware',  # Ajout du middleware personnalisé
]

# REST_FRAMEWORK = {
#     'DEFAULT_AUTHENTICATION_CLASSES': [
#         'rest_framework.authentication.SessionAuthentication',
#     ],
#     'DEFAULT_RENDERER_CLASSES': [
#         'rest_framework.renderers.JSONRenderer',
#     ],
# }
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [],
    'DEFAULT_PERMISSION_CLASSES': [],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
}

ROOT_URLCONF = 'gimao.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'gimao.wsgi.application'

# Neon / managed PostgreSQL uses DATABASE_URL; local Docker keeps MySQL/MariaDB.
if os.getenv('DATABASE_URL'):
    import dj_database_url
    _db = dj_database_url.config(
        default=os.environ['DATABASE_URL'],
        conn_max_age=600,
        conn_health_checks=True,
    )
    if 'postgresql' in _db.get('ENGINE', ''):
        # Neon exige TLS ; DB_SSLMODE permet de desactiver pour un PostgreSQL local.
        _db.setdefault('OPTIONS', {})['sslmode'] = os.getenv('DB_SSLMODE', 'require')
    DATABASES = {'default': _db}
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': os.getenv('DB_NAME') or os.getenv('MYSQL_DATABASE', 'gimao'),
            'USER': os.getenv('DB_USER') or os.getenv('MYSQL_USER', 'root'),
            'PASSWORD': os.getenv('DB_PASSWORD') or os.getenv('MYSQL_PASSWORD', ''),
            'HOST': os.getenv('DB_HOST', 'localhost'),
            'PORT': os.getenv('DB_PORT', '3306'),
            'OPTIONS': {
                'charset': 'utf8mb4',
                'init_command': (
                    "SET sql_mode='STRICT_TRANS_TABLES';"
                ),
            },
        }
    }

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

# Default language and locale presentation: English (US).
# With USE_L10N enabled, dates (MM/DD/YYYY), numbers (1,234.56) and
# currency ($) are formatted using en-US conventions.
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Europe/Paris'
USE_I18N = True
USE_L10N = True
USE_TZ = True
LOCALE_PATHS = [BASE_DIR / 'locale']

STATIC_URL = '/static/'
STATIC_ROOT = Path(os.getenv('STATIC_ROOT', BASE_DIR / 'staticfiles'))
STATICFILES_DIRS = []
SERVE_FRONTEND = os.getenv('SERVE_FRONTEND', '').strip().lower() in ('1', 'true', 'yes')
_frontend_dist = BASE_DIR.parent / 'frontend' / 'dist'
if SERVE_FRONTEND and _frontend_dist.is_dir():
    STATICFILES_DIRS.append(_frontend_dist)

STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}
WHITENOISE_AUTOREFRESH = DEBUG
WHITENOISE_USE_FINDERS = DEBUG

# ============================================
# CORS Configuration
# ============================================
CORS_ALLOW_CREDENTIALS = True

# Headers autorisés
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]

CORS_ALLOW_METHODS = [
    'DELETE',
    'GET',
    'OPTIONS',
    'PATCH',
    'POST',
    'PUT',
]

# ============================================
# Logging
# ============================================
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'cron_file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': os.path.join(MEDIA_ROOT, 'cron_logs/cron.log'),
        },
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'tasks': {
            'handlers': ['cron_file'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}

if ENABLE_SQL_LOGGING:
    LOGGING['loggers']['django.db.backends'] = {
        'handlers': ['console'],
        'level': 'DEBUG',
        'propagate': False,
    }

# ============================================
# Cron Jobs
# ============================================
CRONJOBS = [
    ('0 12 * * *', 'tasks.updateBtStatus.update_bt_status'),
    ('0 0 * * *', 'tasks.updateBtStatus.update_bt_status'),
    ('0 3 * * *', 'tasks.counterCron.update_counter'),
    ('0 0 * * *', 'tasks.updateCalendarDates.update_calendar_counters'),
    ('0 0 * * *', 'tasks.deletedExpiredTokens.delete_useless_tokens'),
]
