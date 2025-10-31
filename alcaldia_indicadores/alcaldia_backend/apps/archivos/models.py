from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError

User = get_user_model()


class ArchivoExcel(models.Model):
    """
    Modelo para almacenar metadatos de archivos Excel subidos
    """
    nombre_archivo = models.CharField(max_length=255)
    archivo = models.FileField(
        upload_to='archivos_excel/%Y/%m/',
        validators=[FileExtensionValidator(allowed_extensions=['xlsx', 'xls'])]
    )
    descripcion = models.TextField(blank=True, null=True)
    usuario_subida = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='archivos_subidos'
    )
    fecha_subida = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    # Metadatos del archivo procesado
    total_filas = models.IntegerField(default=0)
    total_columnas = models.IntegerField(default=0)
    columnas_disponibles = models.JSONField(default=list, blank=True)
    procesado = models.BooleanField(default=False)

    # Campos para filtros comunes (si existen en el archivo)
    anio = models.IntegerField(blank=True, null=True)
    dependencia = models.CharField(max_length=200, blank=True, null=True)

    class Meta:
        verbose_name = 'Archivo Excel'
        verbose_name_plural = 'Archivos Excel'
        db_table = 'archivos_excel'
        ordering = ['-fecha_subida']
        indexes = [
            models.Index(fields=['-fecha_subida']),
            models.Index(fields=['usuario_subida']),
            models.Index(fields=['procesado']),
            models.Index(fields=['anio']),
        ]

    def __str__(self):
        return f"{self.nombre_archivo} - {self.usuario_subida.get_full_name()}"

    # ✨ MÉTODOS HELPER
    def es_procesable(self):
        """Verifica si el archivo puede ser procesado"""
        return self.archivo and not self.procesado

    def tiene_datos(self):
        """Verifica si el archivo tiene registros asociados"""
        return self.registros.exists()

    def get_resumen(self):
        """Retorna un resumen del archivo"""
        return {
            'nombre': self.nombre_archivo,
            'total_filas': self.total_filas,
            'total_columnas': self.total_columnas,
            'procesado': self.procesado,
            'fecha_subida': self.fecha_subida,
            'usuario': self.usuario_subida.get_full_name()
        }

    def marcar_como_procesado(self):
        """Marca el archivo como procesado"""
        self.procesado = True
        self.save(update_fields=['procesado'])

    def get_tamanio_mb(self):
        """Retorna el tamaño del archivo en MB"""
        if self.archivo:
            return round(self.archivo.size / (1024 * 1024), 2)
        return 0

    def clean(self):
        """Validaciones personalizadas"""
        super().clean()
        if self.archivo:
            # Validar tamaño (10MB máximo)
            if self.archivo.size > 10 * 1024 * 1024:
                raise ValidationError({
                    'archivo': 'El archivo no puede ser mayor a 10MB'
                })


class RegistroDato(models.Model):
    """
    Modelo flexible para almacenar cada fila del Excel como JSON
    """
    archivo = models.ForeignKey(
        ArchivoExcel,
        on_delete=models.CASCADE,
        related_name='registros'
    )
    numero_fila = models.IntegerField()
    datos = models.JSONField()  # Toda la fila como JSON

    # Campos extraídos comúnmente para facilitar filtros
    anio = models.IntegerField(blank=True, null=True, db_index=True)
    dependencia = models.CharField(max_length=200, blank=True, null=True, db_index=True)
    indicador = models.CharField(max_length=300, blank=True, null=True)
    valor = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)

    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Registro de Dato'
        verbose_name_plural = 'Registros de Datos'
        db_table = 'registros_datos'
        ordering = ['archivo', 'numero_fila']
        indexes = [
            models.Index(fields=['archivo', 'numero_fila']),
            models.Index(fields=['anio']),
            models.Index(fields=['dependencia']),
            models.Index(fields=['indicador']),
        ]
        unique_together = [['archivo', 'numero_fila']]

    def __str__(self):
        return f"Fila {self.numero_fila} - {self.archivo.nombre_archivo}"

    # ✨ MÉTODOS HELPER
    def get_valor_campo(self, campo):
        """Obtiene el valor de un campo del JSON"""
        if not self.datos:
            return None

        # Buscar exacto
        if campo in self.datos:
            return self.datos[campo]

        # Buscar case-insensitive
        for key, value in self.datos.items():
            if key.lower() == campo.lower():
                return value

        return None

    def tiene_campo(self, campo):
        """Verifica si existe un campo en los datos"""
        if not self.datos:
            return False
        return any(key.lower() == campo.lower() for key in self.datos.keys())

    def save(self, *args, **kwargs):
        """
        Extrae automáticamente campos comunes del JSON para facilitar filtros
        """
        if self.datos:
            # Buscar campos comunes en el JSON (case-insensitive)
            datos_lower = {k.lower(): v for k, v in self.datos.items()}

            # Extraer año
            for key in ['año', 'anio', 'year', 'fecha']:
                if key in datos_lower and datos_lower[key]:
                    try:
                        self.anio = int(datos_lower[key])
                        break
                    except (ValueError, TypeError):
                        pass

            # Extraer dependencia
            for key in ['dependencia', 'area', 'secretaria', 'oficina']:
                if key in datos_lower and datos_lower[key]:
                    self.dependencia = str(datos_lower[key])[:200]
                    break

            # Extraer indicador
            for key in ['indicador', 'nombre_indicador', 'descripcion', 'nombre']:
                if key in datos_lower and datos_lower[key]:
                    self.indicador = str(datos_lower[key])[:300]
                    break

            # Extraer valor numérico
            for key in ['valor', 'cantidad', 'total', 'resultado', 'monto']:
                if key in datos_lower and datos_lower[key]:
                    try:
                        self.valor = float(datos_lower[key])
                        break
                    except (ValueError, TypeError):
                        pass

        super().save(*args, **kwargs)