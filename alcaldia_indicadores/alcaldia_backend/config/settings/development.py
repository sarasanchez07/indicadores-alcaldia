"""
Configuración para DESARROLLO.
Hereda de base.py y agrega configuraciones específicas para desarrollo.

Características:
- DEBUG = True
- CORS más permisivo
- Queries SQL visibles
- Emails a consola
"""

from .base import *

# ============================================
# DEBUG
# ============================================
DEBUG = True

# ============================================
# ALLOWED HOSTS (más permisivo en desarrollo)
# ============================================
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']

# ============================================
# INSTALLED APPS (agregar apps de desarrollo)
# ============================================
INSTALLED_APPS += [
    'django_extensions',  # Si lo instalas: pip install django-extensions
]

# ============================================
# CORS (más permisivo para desarrollo)
# ============================================
CORS_ALLOW_ALL_ORIGINS = True  # ⚠️ Solo para desarrollo

# ============================================
# DATABASES (Opcional: usar SQLite en desarrollo local)
# ============================================
# Si quieres usar SQLite en vez de PostgreSQL en desarrollo:
# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': BASE_DIR / 'db.sqlite3',
#     }
# }

# ============================================
# EMAIL (enviar a consola en desarrollo)
# ============================================
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# ============================================
# LOGGING (más verbose en desarrollo)
# ============================================
LOGGING['loggers']['apps']['level'] = 'DEBUG'
LOGGING['loggers']['django']['level'] = 'DEBUG'

# ============================================
# DJANGO DEBUG TOOLBAR (Opcional)
# ============================================
# Si instalas: pip install django-debug-toolbar
# INSTALLED_APPS += ['debug_toolbar']
# MIDDLEWARE += ['debug_toolbar.middleware.DebugToolbarMiddleware']
# INTERNAL_IPS = ['127.0.0.1']

# ============================================
# CACHING (Sin caché en desarrollo)
# ============================================
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.dummy.DummyCache',
    }
}

# ============================================
# MOSTRAR QUERIES SQL (Útil para debug)
# ============================================
# Descomenta si quieres ver todas las queries SQL en consola
# LOGGING['loggers']['django.db.backends'] = {
#     'handlers': ['console'],
#     'level': 'DEBUG',
# }

print("⚙️ Configuración DEVELOPMENT cargada")