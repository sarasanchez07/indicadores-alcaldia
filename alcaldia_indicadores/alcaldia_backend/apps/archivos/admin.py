from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import ArchivoExcel, RegistroDato


@admin.register(ArchivoExcel)
class ArchivoExcelAdmin(admin.ModelAdmin):
    list_display = (
        'nombre_archivo',
        'usuario_subida_display',
        'total_filas',
        'total_columnas',
        'procesado_badge',
        'anio',
        'dependencia',
        'tamanio_display',
        'fecha_subida'
    )
    list_filter = (
        'procesado',
        'anio',
        'dependencia',
        'fecha_subida',
        'usuario_subida'
    )
    search_fields = (
        'nombre_archivo',
        'descripcion',
        'dependencia',
        'usuario_subida__email',
        'usuario_subida__first_name',
        'usuario_subida__last_name'
    )
    readonly_fields = (
        'fecha_subida',
        'fecha_actualizacion',
        'total_filas',
        'total_columnas',
        'columnas_disponibles',
        'procesado',
        'anio',
        'dependencia',
        'archivo_preview'
    )
    ordering = ('-fecha_subida',)

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'nombre_archivo',
                'archivo',
                'archivo_preview',
                'descripcion',
                'usuario_subida'
            )
        }),
        ('Metadatos del Archivo', {
            'fields': (
                'total_filas',
                'total_columnas',
                'columnas_disponibles',
                'procesado',
                'anio',
                'dependencia'
            ),
            'classes': ('collapse',)
        }),
        ('Fechas', {
            'fields': ('fecha_subida', 'fecha_actualizacion'),
            'classes': ('collapse',)
        }),
    )

    actions = [
        'marcar_como_procesado',
        'reprocesar_archivos',
        'eliminar_registros'
    ]

    # ========== COLUMNAS PERSONALIZADAS ==========

    @admin.display(description='Usuario')
    def usuario_subida_display(self, obj):
        """Muestra el nombre del usuario con enlace"""
        url = reverse('admin:authentication_customuser_change', args=[obj.usuario_subida.id])
        return format_html(
            '<a href="{}">{}</a>',
            url,
            obj.usuario_subida.get_full_name() or obj.usuario_subida.email
        )

    @admin.display(description='Estado', boolean=True)
    def procesado_badge(self, obj):
        """Badge de procesado"""
        return obj.procesado

    @admin.display(description='Tamaño')
    def tamanio_display(self, obj):
        """Muestra el tamaño del archivo"""
        tamanio = obj.get_tamanio_mb()
        if tamanio < 1:
            return format_html(
                '<span style="color: green;">{:.2f} MB</span>',
                tamanio
            )
        elif tamanio < 5:
            return format_html(
                '<span style="color: orange;">{:.2f} MB</span>',
                tamanio
            )
        else:
            return format_html(
                '<span style="color: red;">{:.2f} MB</span>',
                tamanio
            )

    @admin.display(description='Vista Previa')
    def archivo_preview(self, obj):
        """Muestra información del archivo"""
        if not obj.archivo:
            return "No hay archivo"

        info = f"""
        <div style="padding: 10px; background: #f8f9fa; border-radius: 5px;">
            <strong>Archivo:</strong> {obj.archivo.name}<br>
            <strong>Tamaño:</strong> {obj.get_tamanio_mb()} MB<br>
            <strong>URL:</strong> <a href="{obj.archivo.url}" target="_blank">Descargar</a>
        </div>
        """
        return mark_safe(info)

    # ========== ACCIONES PERSONALIZADAS ==========

    @admin.action(description='✅ Marcar como procesado')
    def marcar_como_procesado(self, request, queryset):
        """Marca archivos como procesados"""
        count = queryset.update(procesado=True)
        self.message_user(
            request,
            f'{count} archivo(s) marcado(s) como procesado.'
        )

    @admin.action(description='🔄 Reprocesar archivos')
    def reprocesar_archivos(self, request, queryset):
        """Reprocesa archivos seleccionados"""
        from .services.archivo_service import ArchivoService

        exitosos = 0
        errores = 0

        for archivo in queryset:
            success, message = ArchivoService.reprocesar_archivo(archivo)
            if success:
                exitosos += 1
            else:
                errores += 1

        self.message_user(
            request,
            f'Reprocesados: {exitosos} exitoso(s), {errores} error(es)'
        )

    @admin.action(description='🗑️ Eliminar registros asociados')
    def eliminar_registros(self, request, queryset):
        """Elimina registros asociados a los archivos"""
        total = 0
        for archivo in queryset:
            count = archivo.registros.count()
            archivo.registros.all().delete()
            archivo.procesado = False
            archivo.save()
            total += count

        self.message_user(
            request,
            f'{total} registro(s) eliminado(s) de {queryset.count()} archivo(s)'
        )

    # ========== CONFIGURACIÓN ADICIONAL ==========

    def get_queryset(self, request):
        """Optimiza consultas"""
        qs = super().get_queryset(request)
        return qs.select_related('usuario_subida')


@admin.register(RegistroDato)
class RegistroDatoAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'archivo_link',
        'numero_fila',
        'anio',
        'dependencia',
        'indicador',
        'valor',
        'fecha_creacion'
    )
    list_filter = (
        'anio',
        'dependencia',
        'archivo',
        'fecha_creacion'
    )
    search_fields = (
        'indicador',
        'dependencia',
        'archivo__nombre_archivo'
    )
    readonly_fields = (
        'archivo',
        'numero_fila',
        'datos',
        'anio',
        'dependencia',
        'indicador',
        'valor',
        'fecha_creacion',
        'datos_formatted'
    )
    ordering = ('-fecha_creacion',)

    fieldsets = (
        ('Información del Registro', {
            'fields': ('archivo', 'numero_fila')
        }),
        ('Campos Extraídos', {
            'fields': ('anio', 'dependencia', 'indicador', 'valor')
        }),
        ('Datos Completos (JSON)', {
            'fields': ('datos_formatted',),
            'classes': ('collapse',)
        }),
        ('Metadatos', {
            'fields': ('fecha_creacion',),
            'classes': ('collapse',)
        }),
    )

    # ========== COLUMNAS PERSONALIZADAS ==========

    @admin.display(description='Archivo')
    def archivo_link(self, obj):
        """Muestra enlace al archivo"""
        url = reverse('admin:archivos_archivoexcel_change', args=[obj.archivo.id])
        return format_html(
            '<a href="{}">{}</a>',
            url,
            obj.archivo.nombre_archivo
        )

    @admin.display(description='Datos JSON')
    def datos_formatted(self, obj):
        """Muestra los datos JSON formateados"""
        import json
        try:
            formatted = json.dumps(obj.datos, indent=2, ensure_ascii=False)
            return format_html(
                '<pre style="background: #f8f9fa; padding: 10px; '
                'border-radius: 5px; max-height: 400px; overflow: auto;">{}</pre>',
                formatted
            )
        except:
            return str(obj.datos)

    # ========== CONFIGURACIÓN ADICIONAL ==========

    def get_queryset(self, request):
        """Optimiza consultas"""
        qs = super().get_queryset(request)
        return qs.select_related('archivo')

    def has_add_permission(self, request):
        """No permitir agregar registros manualmente"""
        return False

    def has_change_permission(self, request, obj=None):
        """No permitir editar registros"""
        return False