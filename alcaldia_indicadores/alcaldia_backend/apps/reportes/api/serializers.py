from rest_framework import serializers
from ..models import ReporteGenerado, ConfiguracionGrafico


class ReporteGeneradoSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo ReporteGenerado
    """
    usuario_generador_nombre = serializers.CharField(
        source='usuario_generador.get_full_name',
        read_only=True
    )
    archivo_url = serializers.SerializerMethodField()
    nombre_archivo = serializers.CharField(source='nombre_archivo', read_only=True)
    tiene_archivo = serializers.BooleanField(source='tiene_archivo', read_only=True)

    class Meta:
        model = ReporteGenerado
        fields = [
            'id', 'titulo', 'descripcion', 'datos', 'tipo_reporte',
            'filtros_aplicados', 'archivos_incluidos', 'usuario_generador',
            'usuario_generador_nombre', 'archivo_generado', 'archivo_url',
            'nombre_archivo', 'tiene_archivo', 'fecha_generacion'
        ]
        read_only_fields = [
            'id', 'usuario_generador', 'archivo_generado',
            'fecha_generacion', 'datos'
        ]

    def get_archivo_url(self, obj):
        """Obtiene la URL del archivo generado"""
        if obj.archivo_generado:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.archivo_generado.url)
            return obj.archivo_generado.url
        return None


class ReporteGeneradoListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado para listar reportes
    """
    usuario_generador_nombre = serializers.CharField(
        source='usuario_generador.get_full_name',
        read_only=True
    )
    tiene_archivo = serializers.BooleanField(source='tiene_archivo', read_only=True)

    class Meta:
        model = ReporteGenerado
        fields = [
            'id', 'titulo', 'tipo_reporte', 'usuario_generador_nombre',
            'tiene_archivo', 'fecha_generacion'
        ]


class GenerarReporteSerializer(serializers.Serializer):
    """
    Serializer para solicitud de generación de reportes
    """
    titulo = serializers.CharField(
        max_length=300,
        required=False,
        default="Reporte de Indicadores"
    )
    descripcion = serializers.CharField(
        required=False,
        allow_blank=True
    )
    filtros = serializers.JSONField(
        required=False,
        default=dict
    )
    incluir_graficos = serializers.BooleanField(
        required=False,
        default=True
    )
    campos_incluir = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        help_text="Lista de campos a incluir en el reporte"
    )

    def validate_filtros(self, value):
        """Valida que los filtros sean un diccionario válido"""
        if not isinstance(value, dict):
            raise serializers.ValidationError(
                "Los filtros deben ser un objeto JSON válido"
            )
        return value


class ConfiguracionGraficoSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo ConfiguracionGrafico
    """
    usuario_creador_nombre = serializers.CharField(
        source='usuario_creador.get_full_name',
        read_only=True
    )

    class Meta:
        model = ConfiguracionGrafico
        fields = [
            'id', 'nombre', 'tipo_grafico', 'configuracion',
            'usuario_creador', 'usuario_creador_nombre',
            'fecha_creacion', 'fecha_actualizacion'
        ]
        read_only_fields = [
            'id', 'usuario_creador', 'fecha_creacion', 'fecha_actualizacion'
        ]

    def validate_configuracion(self, value):
        """Valida que la configuración sea un JSON válido"""
        if not isinstance(value, dict):
            raise serializers.ValidationError(
                "La configuración debe ser un objeto JSON válido"
            )
        return value


class ExportarDatosSerializer(serializers.Serializer):
    """
    Serializer para exportar datos
    """
    formato = serializers.ChoiceField(
        choices=['excel', 'csv', 'json'],
        default='excel'
    )
    filtros = serializers.JSONField(
        required=False,
        default=dict
    )
    incluir_metadatos = serializers.BooleanField(
        default=True
    )
    campos_incluir = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        help_text="Lista de campos a incluir en la exportación"
    )

    def validate_filtros(self, value):
        """Valida que los filtros sean un JSON válido"""
        if not isinstance(value, dict):
            raise serializers.ValidationError(
                "Los filtros deben ser un objeto JSON válido"
            )
        return value


class EstadisticasReportesSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de reportes
    """
    total_reportes = serializers.IntegerField()
    reportes_pdf = serializers.IntegerField()
    reportes_excel = serializers.IntegerField()
    reportes_grafico = serializers.IntegerField()
    reportes_ultimo_mes = serializers.IntegerField()
    usuarios_activos = serializers.IntegerField()


class DashboardDataSerializer(serializers.Serializer):
    """
    Serializer para datos del dashboard
    """
    total_funcionarios = serializers.IntegerField()
    total_reportes = serializers.IntegerField()
    ultimo_reporte = serializers.DictField(allow_null=True)