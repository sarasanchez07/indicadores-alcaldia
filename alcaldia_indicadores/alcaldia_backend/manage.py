#!/usr/bin/env python
"""
Django's command-line utility for administrative tasks.

Uso:
    python manage.py runserver              # Iniciar servidor
    python manage.py makemigrations         # Crear migraciones
    python manage.py migrate                # Aplicar migraciones
    python manage.py createsuperuser        # Crear admin
    python manage.py test                   # Ejecutar tests
    python manage.py shell                  # Shell interactivo
"""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc

    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()