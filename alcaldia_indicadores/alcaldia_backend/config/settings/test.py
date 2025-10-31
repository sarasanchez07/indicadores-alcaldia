"""
Configuración para TESTING.
Hereda de base.py y optimiza para tests rápidos.

Características:
- Base de datos en memoria
- Sin migraciones complejas
- Sin caché
- Logging mínimo
"""

from .base import *

# ============================================
# DEBUG
# ============================================
DEBUG = False

# ============================================
# DATABASES (SQLite en memoria para tests rápidos)
# ============================================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',  # Base de datos en RAM
    }
}

# ============================================
# PASSWORD HASHERS (más rápidos para tests)
# ============================================
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

# ============================================
# EMAIL (no enviar emails en tests)
# ============================================
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# ============================================
# CACHING (sin caché en tests)
# ============================================
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.dummy.DummyCache',
    }
}

# ============================================
# LOGGING (mínimo en tests)
# ============================================
LOGGING['handlers']['console']['level'] = 'ERROR'
LOGGING['loggers']['apps']['level'] = 'ERROR'
LOGGING['loggers']['django']['level'] = 'ERROR'

# Desactivar logging de archivos en tests
LOGGING['handlers'].pop('file', None)

# ============================================
# CELERY (modo eager - ejecutar sincrónicamente)
# ============================================
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# ============================================
# MIDDLEWARE (remover algunos para tests más rápidos)
# ============================================
MIDDLEWARE = [m for m in MIDDLEWARE if 'whitenoise' not in m.lower()]

# ============================================
# STATICFILES (desactivar en tests)
# ============================================
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.StaticFilesStorage'

print("🧪 Configuración TEST cargada")