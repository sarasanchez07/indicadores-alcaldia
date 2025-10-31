from django.db import models
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

User = get_user_model()


class ReporteGenerado(models.Model):
    """
    Modelo para rastrear los reportes generados
    """
    TIPO_REPORTE_CHOICES = [
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
        ('grafico', 'Gráfico'),
    ]

    titulo = models.CharField(max_length=300)
    descripcion = models.TextField(blank=True, null=True)
    datos = models.JSONField(default=dict, blank=True, null=True)
    tipo_reporte = models.CharField(
        max_length=20,
        choices=TIPO_REPORTE_CHOICES,
        default='pdf'
    )

    # Filtros aplicados (almacenados como JSON)
    filtros_aplicados = models.JSONField(default=dict, blank=True)

    # Archivos relacionados
    archivos_incluidos = models.ManyToManyField(
        'archivos.ArchivoExcel',
        blank=True,
        related_name='reportes_relacionados'
    )

    # Usuario que generó el reporte
    usuario_generador = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reportes_generados'
    )

    # Archivo del reporte generado
    archivo_generado = models.FileField(
        upload_to='reportes_generados/',
        blank=True,
        null=True
    )

    fecha_generacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Reporte Generado'
        verbose_name_plural = 'Reportes Generados'
        db_table = 'reportes_generados'
        ordering = ['-fecha_generacion']
        indexes = [
            models.Index(fields=['usuario_generador', '-fecha_generacion']),
            models.Index(fields=['tipo_reporte']),
        ]

    def __str__(self):
        return f"{self.titulo} - {self.usuario_generador.get_full_name()}"

    def clean(self):
        """Validación personalizada"""
        super().clean()
        if self.tipo_reporte not in dict(self.TIPO_REPORTE_CHOICES):
            raise ValidationError('Tipo de reporte no válido')

    @property
    def tiene_archivo(self):
        """Verifica si el reporte tiene archivo generado"""
        return bool(self.archivo_generado)

    @property
    def nombre_archivo(self):
        """Retorna el nombre del archivo si existe"""
        if self.archivo_generado:
            return self.archivo_generado.name.split('/')[-1]
        return None

    @property
    def extension_archivo(self):
        """Retorna la extensión del archivo"""
        if self.tiene_archivo:
            return self.tipo_reporte
        return None


class ConfiguracionGrafico(models.Model):
    """
    Modelo para almacenar configuraciones de gráficos personalizados
    """
    TIPO_GRAFICO_CHOICES = [
        ('bar', 'Barras'),
        ('line', 'Líneas'),
        ('pie', 'Circular'),
        ('scatter', 'Dispersión'),
    ]

    nombre = models.CharField(max_length=200)
    tipo_grafico = models.CharField(
        max_length=20,
        choices=TIPO_GRAFICO_CHOICES,
        default='bar'
    )
    configuracion = models.JSONField(default=dict)

    usuario_creador = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='configuraciones_graficos'
    )

    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Configuración de Gráfico'
        verbose_name_plural = 'Configuraciones de Gráficos'
        db_table = 'configuraciones_graficos'
        ordering = ['-fecha_creacion']
        indexes = [
            models.Index(fields=['usuario_creador', '-fecha_creacion']),
        ]
        permissions = [
            ("puede_generar_reportes", "Puede generar reportes"),
            ("puede_exportar_datos", "Puede exportar datos"),
        ]

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_grafico_display()})"

    def clean(self):
        """Validación personalizada"""
        super().clean()
        if not isinstance(self.configuracion, dict):
            raise ValidationError('La configuración debe ser un diccionario JSON válido')
        if self.tipo_grafico not in dict(self.TIPO_GRAFICO_CHOICES):
            raise ValidationError('Tipo de gráfico no válido')

    @property
    def es_del_usuario(self):
        """Helper para verificar propiedad en templates"""
        def check(user):
            return self.usuario_creador == user
        return check