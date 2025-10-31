from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import ReporteGenerado, ConfiguracionGrafico


@admin.register(ReporteGenerado)
class ReporteGeneradoAdmin(admin.ModelAdmin):
    """
    Admin para ReporteGenerado
    """
    list_display = [
        'id', 'titulo', 'tipo_reporte', 'usuario_generador',
        'tiene_archivo_display', 'fecha_generacion'
    ]
    list_filter = ['tipo_reporte', 'fecha_generacion', 'usuario_generador']
    search_fields = ['titulo', 'descripcion', 'usuario_generador__email']
    readonly_fields = ['fecha_generacion', 'archivo_preview']
    filter_horizontal = ['archivos_incluidos']

    fieldsets = (
        ('Información General', {
            'fields': ('titulo', 'descripcion', 'tipo_reporte')
        }),
        ('Usuario y Fecha', {
            'fields': ('usuario_generador', 'fecha_generacion')
        }),
        ('Filtros y Datos', {
            'fields': ('filtros_aplicados', 'datos'),
            'classes': ('collapse',)
        }),
        ('Archivos', {
            'fields': ('archivos_incluidos', 'archivo_generado', 'archivo_preview')
        }),
    )

    def tiene_archivo_display(self, obj):
        """Muestra si tiene archivo generado"""
        if obj.tiene_archivo:
            return format_html(
                '<span style="color: green;">✓ Sí</span>'
            )
        return format_html(
            '<span style="color: red;">✗ No</span>'
        )

    tiene_archivo_display.short_description = 'Tiene Archivo'

    def archivo_preview(self, obj):
        """Muestra preview del archivo"""
        if obj.tiene_archivo:
            url = obj.archivo_generado.url
            download_url = reverse('admin:reportes_reportegenerado_download', args=[obj.id])
            return format_html(
                '<a href="{}" target="_blank">Ver archivo</a> | '
                '<a href="{}" download>Descargar</a>',
                url, download_url
            )
        return "No hay archivo disponible"

    archivo_preview.short_description = 'Vista Previa'

    def get_queryset(self, request):
        """Optimizar queryset"""
        return super().get_queryset(request).select_related(
            'usuario_generador'
        ).prefetch_related('archivos_incluidos')

    actions = ['eliminar_archivos_generados']

    def eliminar_archivos_generados(self, request, queryset):
        """Acción para eliminar archivos generados"""
        count = 0
        for reporte in queryset:
            if reporte.archivo_generado:
                reporte.archivo_generado.delete()
                count += 1

        self.message_user(
            request,
            f'{count} archivo(s) eliminado(s) exitosamente.'
        )

    eliminar_archivos_generados.short_description = 'Eliminar archivos generados'


@admin.register(ConfiguracionGrafico)
class ConfiguracionGraficoAdmin(admin.ModelAdmin):
    """
    Admin para ConfiguracionGrafico
    """
    list_display = [
        'id', 'nombre', 'tipo_grafico', 'usuario_creador',
        'fecha_creacion', 'fecha_actualizacion'
    ]
    list_filter = ['tipo_grafico', 'fecha_creacion', 'usuario_creador']
    search_fields = ['nombre', 'usuario_creador__email']
    readonly_fields = ['fecha_creacion', 'fecha_actualizacion']

    fieldsets = (
        ('Información General', {
            'fields': ('nombre', 'tipo_grafico', 'usuario_creador')
        }),
        ('Configuración', {
            'fields': ('configuracion',),
            'classes': ('collapse',)
        }),
        ('Fechas', {
            'fields': ('fecha_creacion', 'fecha_actualizacion'),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        """Optimizar queryset"""
        return super().get_queryset(request).select_related('usuario_creador')

    def save_model(self, request, obj, form, change):
        """Guardar modelo con validación"""
        if not change:
            obj.usuario_creador = request.user
        super().save_model(request, obj, form, change)