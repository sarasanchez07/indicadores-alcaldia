from rest_framework import serializers
from apps.archivos.models import ArchivoExcel, RegistroDato
from django.core.files.uploadedfile import UploadedFile


class ArchivoExcelSerializer(serializers.ModelSerializer):
    """
    Serializer completo para ArchivoExcel
    """
    usuario_subida_nombre = serializers.CharField(
        source='usuario_subida.get_full_name',
        read_only=True
    )
    archivo_url = serializers.SerializerMethodField()
    tamanio_mb = serializers.SerializerMethodField()
    resumen = serializers.SerializerMethodField()

    class Meta:
        model = ArchivoExcel
        fields = [
            'id', 'nombre_archivo', 'archivo', 'archivo_url', 'descripcion',
            'usuario_subida', 'usuario_subida_nombre', 'fecha_subida',
            'fecha_actualizacion', 'total_filas', 'total_columnas',
            'columnas_disponibles', 'procesado', 'anio', 'dependencia',
            'tamanio_mb', 'resumen'
        ]
        read_only_fields = [
            'id', 'usuario_subida', 'fecha_subida', 'fecha_actualizacion',
            'total_filas', 'total_columnas', 'columnas_disponibles',
            'procesado', 'anio', 'dependencia'
        ]

    def get_archivo_url(self, obj):
        if obj.archivo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.archivo.url)
            return obj.archivo.url
        return None

    def get_tamanio_mb(self, obj):
        return obj.get_tamanio_mb()

    def get_resumen(self, obj):
        return obj.get_resumen()

    def validate_archivo(self, value):
        """Valida el archivo Excel"""
        if not isinstance(value, UploadedFile):
            raise serializers.ValidationError("Debe proporcionar un archivo válido")

        # Validar extensión
        ext = value.name.split('.')[-1].lower()
        if ext not in ['xlsx', 'xls']:
            raise serializers.ValidationError(
                f"Extensión no permitida. Solo se aceptan: .xlsx, .xls"
            )

        # Validar tamaño (10MB)
        if value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError(
                "El archivo no puede ser mayor a 10MB"
            )

        return value


class ArchivoExcelListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado para listar archivos
    """
    usuario_subida_nombre = serializers.CharField(
        source='usuario_subida.get_full_name',
        read_only=True
    )
    tamanio_mb = serializers.SerializerMethodField()

    class Meta:
        model = ArchivoExcel
        fields = [
            'id', 'nombre_archivo', 'descripcion', 'usuario_subida_nombre',
            'fecha_subida', 'total_filas', 'total_columnas', 'procesado',
            'anio', 'dependencia', 'tamanio_mb'
        ]

    def get_tamanio_mb(self, obj):
        return obj.get_tamanio_mb()


class RegistroDatoSerializer(serializers.ModelSerializer):
    """
    Serializer para RegistroDato
    """
    archivo_nombre = serializers.CharField(
        source='archivo.nombre_archivo',
        read_only=True
    )

    class Meta:
        model = RegistroDato
        fields = [
            'id', 'archivo', 'archivo_nombre', 'numero_fila', 'datos',
            'anio', 'dependencia', 'indicador', 'valor', 'fecha_creacion'
        ]
        read_only_fields = ['id', 'fecha_creacion']


class FiltroSerializer(serializers.Serializer):
    """
    Serializer para filtros de búsqueda
    """
    archivo_id = serializers.IntegerField(required=False)
    anio = serializers.IntegerField(required=False)
    dependencia = serializers.CharField(required=False, allow_blank=True)
    indicador = serializers.CharField(required=False, allow_blank=True)

    # Búsqueda por texto en campos JSON
    busqueda_texto = serializers.DictField(required=False)

    def validate_busqueda_texto(self, value):
        """Valida estructura de búsqueda de texto"""
        if value:
            if 'campo' not in value or 'valor' not in value:
                raise serializers.ValidationError(
                    "busqueda_texto debe contener 'campo' y 'valor'"
                )
        return value


class EstadisticasSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de archivos
    """
    total_archivos = serializers.IntegerField()
    total_registros = serializers.IntegerField()
    archivos_procesados = serializers.IntegerField()
    dependencias_unicas = serializers.IntegerField()
    anos_disponibles = serializers.ListField(child=serializers.IntegerField())
    dependencias_disponibles = serializers.ListField(child=serializers.CharField())


class GraficoSerializer(serializers.Serializer):
    """
    Serializer para datos de gráficos
    """
    tipo_grafico = serializers.CharField()
    filtros = serializers.DictField(required=False)

    def validate_tipo_grafico(self, value):
        """Valida que el tipo de gráfico sea permitido"""
        # Permitir tipos dinámicos (por_campo)
        if not value.startswith('por_'):
            raise serializers.ValidationError(
                "El tipo de gráfico debe empezar con 'por_'"
            )
        return value


class CargaMasivaSerializer(serializers.Serializer):
    """
    Serializer para carga masiva de archivos
    """
    archivos = serializers.ListField(
        child=serializers.FileField(),
        min_length=1,
        max_length=10,
        help_text="Lista de archivos Excel para procesar (máximo 10)"
    )
    descripcion_general = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Descripción que se aplicará a todos los archivos"
    )

    def validate_archivos(self, value):
        """Valida que todos sean archivos Excel válidos"""
        for archivo in value:
            ext = archivo.name.split('.')[-1].lower()
            if ext not in ['xlsx', 'xls']:
                raise serializers.ValidationError(
                    f"Archivo '{archivo.name}': Solo se aceptan archivos .xlsx o .xls"
                )

            if archivo.size > 10 * 1024 * 1024:
                raise serializers.ValidationError(
                    f"Archivo '{archivo.name}': No puede ser mayor a 10MB"
                )

        return value


class ColumnaSerializer(serializers.Serializer):
    """
    Serializer para respuesta de columnas disponibles
    """
    columnas = serializers.ListField(child=serializers.CharField())
    total_columnas = serializers.IntegerField()
    total_filas = serializers.IntegerField()
    archivo_id = serializers.IntegerField()
    nombre_archivo = serializers.CharField()