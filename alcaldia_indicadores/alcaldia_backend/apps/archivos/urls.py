from django.urls import path
from .api.views import (
    # Gestión de archivos
    ArchivoExcelListCreateView,
    ArchivoExcelDetailView,

    # Gestión de registros
    RegistroDatoListView,

    # Estadísticas
    estadisticas_view,
    resumen_archivo_view,
    valores_unicos_view,

    # Gráficos
    generar_grafico_view,

    # Carga masiva
    carga_masiva_view,

    # Columnas
    columnas_disponibles_view,

    # Búsqueda
    buscar_registros_view,
)

app_name = 'archivos'

urlpatterns = [
    # ========== GESTIÓN DE ARCHIVOS EXCEL ==========
    path('archivos/', ArchivoExcelListCreateView.as_view(), name='archivo_list_create'),
    path('archivos/<int:pk>/', ArchivoExcelDetailView.as_view(), name='archivo_detail'),

    # ========== COLUMNAS Y RESUMEN ==========
    path('columnas-disponibles/', columnas_disponibles_view, name='columnas_disponibles'),
    path('archivos/<int:archivo_id>/resumen/', resumen_archivo_view, name='archivo_resumen'),

    # ========== GESTIÓN DE REGISTROS ==========
    path('registros/', RegistroDatoListView.as_view(), name='registro_list'),
    path('registros/buscar/', buscar_registros_view, name='registro_buscar'),

    # ========== ESTADÍSTICAS Y ANÁLISIS ==========
    path('estadisticas/', estadisticas_view, name='estadisticas'),
    path('valores-unicos/', valores_unicos_view, name='valores_unicos'),

    # ========== GRÁFICOS ==========
    path('generar-grafico/', generar_grafico_view, name='generar_grafico'),

    # ========== CARGA MASIVA ==========
    path('carga-masiva/', carga_masiva_view, name='carga_masiva'),
]