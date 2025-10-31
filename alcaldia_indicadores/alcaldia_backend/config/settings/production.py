"""
Configuración para PRODUCCIÓN.
Hereda de base.py y agrega configuraciones de seguridad para producción.

Características:
- DEBUG = False
- HTTPS obligatorio
- Cookies seguras
- HSTS activado
- Caché con Redis
"""
from distutils.command.config import config

from .base import *

# ============================================
# DEBUG (SIEMPRE False en producción)
# ============================================
DEBUG = False

# ============================================
# SECURITY
# ============================================
SECURE_SSL_REDIRECT = True  # Forzar HTTPS
SECURE_HSTS_SECONDS = 31536000  # 1 año
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# ============================================
# ALLOWED HOSTS (debe venir de .env en producción)
# ============================================
# Ejemplo: ALLOWED_HOSTS=tudominio.com,www.tudominio.com
ALLOWED_HOSTS = config('ALLOWED_HOSTS').split(',')

# ============================================
# DATABASES (con más opciones para producción)
# ============================================
DATABASES['default'].update({
    'CONN_MAX_AGE': 600,
    'OPTIONS': {
        'connect_timeout': 10,
        'sslmode': 'require',  # ⚠️ Quitar si tu PostgreSQL no usa SSL
    }
})

# ============================================
# CACHING (Redis en producción)
# ============================================
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': config('REDIS_URL', default='redis://127.0.0.1:6379/1'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            'SOCKET_CONNECT_TIMEOUT': 5,
            'SOCKET_TIMEOUT': 5,
            'COMPRESSOR': 'django_redis.compressors.zlib.ZlibCompressor',
            'CONNECTION_POOL_KWARGS': {'max_connections': 50}
        }
    }
}

# ============================================
# SESSION (usar Redis para sesiones)
# ============================================
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'default'

# ============================================
# EMAIL (SMTP real en producción)
# ============================================
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default=EMAIL_HOST_USER)

# ============================================
# LOGGING (más estricto en producción)
# ============================================
LOGGING['loggers']['apps']['level'] = 'INFO'
LOGGING['loggers']['django']['level'] = 'WARNING'

# Agregar handler para errores críticos
LOGGING['handlers']['mail_admins'] = {
    'level': 'ERROR',
    'class': 'django.utils.log.AdminEmailHandler',
    'include_html': True,
}

LOGGING['loggers']['django.request'] = {
    'handlers': ['mail_admins', 'file'],
    'level': 'ERROR',
    'propagate': False,
}

# ============================================
# ADMINS (para recibir emails de errores)
# ============================================
ADMINS = [
    ('Admin', config('ADMIN_EMAIL', default='admin@alcaldia.gov.co')),
]

# ============================================
# SENTRY (Monitoreo de errores - Opcional)
# ============================================
# Si usas Sentry: pip install sentry-sdk
# import sentry_sdk
# from sentry_sdk.integrations.django import DjangoIntegration
#
# sentry_sdk.init(
#     dsn=config('SENTRY_DSN', default=''),
#     integrations=[DjangoIntegration()],
#     traces_sample_rate=0.1,
#     send_default_pii=False
# )

# ============================================
# CELERY (para tareas asíncronas)
# ============================================
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default='redis://127.0.0.1:6379/0')
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default='redis://127.0.0.1:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

print("🔒 Configuración PRODUCTION cargada")