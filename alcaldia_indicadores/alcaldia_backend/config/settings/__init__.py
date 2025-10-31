"""
Configuración de settings según el entorno.
Detecta automáticamente qué configuración usar.
"""

import os

# Detectar entorno desde variable de entorno
ENVIRONMENT = os.getenv('DJANGO_ENV', 'development')

# Importar settings según el entorno
if ENVIRONMENT == 'production':
    from .production import *
elif ENVIRONMENT == 'test':
    from .test import *
else:
    from .development import *

print(f"🚀 Django ejecutándose en modo: {ENVIRONMENT.upper()}")


