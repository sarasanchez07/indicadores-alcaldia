from django.apps import AppConfig


class ReportesConfig(AppConfig):
    """
    Configuración de la app de reportes
    """
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.reportes'
    verbose_name = 'Reportes y Gráficos'

    def ready(self):
        """
        Importar señales y otras inicializaciones
        """
        # Aquí se pueden importar señales si se necesitan en el futuro
        # import apps.reportes.signals
        pass