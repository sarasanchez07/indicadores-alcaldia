from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.http import HttpResponse
from django.utils import timezone

from ..models import ReporteGenerado, ConfiguracionGrafico
from .serializers import (
    ReporteGeneradoSerializer,
    ReporteGeneradoListSerializer,
    GenerarReporteSerializer,
    ConfiguracionGraficoSerializer,
    ExportarDatosSerializer,
    EstadisticasReportesSerializer,
    DashboardDataSerializer
)
from .permissions import (
    PuedeGenerarReportes,
    PuedeGenerarGraficos,
    PuedeEliminarReporte,
    PuedeExportarDatos,
    PuedeVerReporte,
    PuedeDescargarReporte,
    PuedeGestionarConfiguracionGrafico
)
from ..services.reporte_service import ReporteService
from ..services.grafico_service import GraficoService
from ..services.exportacion_service import ExportacionService


class ReporteGeneradoListView(generics.ListAPIView):
    """
    Vista para listar reportes generados
    """
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        return ReporteGeneradoListSerializer

    def get_queryset(self):
        user = self.request.user
        service = ReporteService(user)

        # Filtros opcionales
        tipo_reporte = self.request.query_params.get('tipo_reporte')

        return service.obtener_reportes_usuario(tipo_reporte=tipo_reporte)


class ReporteGeneradoDetailView(generics.RetrieveDestroyAPIView):
    """
    Vista para ver y eliminar reportes específicos
    """
    serializer_class = ReporteGeneradoSerializer
    permission_classes = [PuedeVerReporte]

    def get_queryset(self):
        user = self.request.user
        service = ReporteService(user)
        return service.obtener_reportes_usuario()

    def perform_destroy(self, instance):
        """Eliminar reporte usando el servicio"""
        service = ReporteService(self.request.user)
        service.eliminar_reporte(instance.id)


@api_view(['POST'])
@permission_classes([PuedeGenerarReportes])
def generar_reporte_pdf_view(request):
    """
    Vista para generar reporte en PDF
    """
    serializer = GenerarReporteSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        # Obtener parámetros validados
        titulo = serializer.validated_data.get('titulo', 'Reporte de Indicadores')
        descripcion = serializer.validated_data.get('descripcion', '')
        filtros = serializer.validated_data.get('filtros', {})
        incluir_graficos = serializer.validated_data.get('incluir_graficos', True)

        # Crear servicio y generar PDF
        service = ReporteService(request.user)
        reporte = service.generar_reporte_pdf(
            titulo=titulo,
            descripcion=descripcion,
            filtros=filtros,
            incluir_graficos=incluir_graficos
        )

        # Serializar respuesta
        reporte_serializer = ReporteGeneradoSerializer(
            reporte,
            context={'request': request}
        )

        return Response({
            'success': True,
            'mensaje': 'Reporte PDF generado exitosamente',
            'reporte': reporte_serializer.data
        })

    except Exception as e:
        return Response({
            'success': False,
            'error': f'Error al generar reporte: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([PuedeGenerarReportes])
def generar_reporte_excel_view(request):
    """
    Vista para generar reporte en Excel
    """
    serializer = GenerarReporteSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        # Obtener parámetros validados
        titulo = serializer.validated_data.get('titulo', 'Reporte de Indicadores')
        descripcion = serializer.validated_data.get('descripcion', '')
        filtros = serializer.validated_data.get('filtros', {})

        # Crear servicio y generar Excel
        service = ReporteService(request.user)
        reporte = service.generar_reporte_excel(
            titulo=titulo,
            descripcion=descripcion,
            filtros=filtros
        )

        # Serializar respuesta
        reporte_serializer = ReporteGeneradoSerializer(
            reporte,
            context={'request': request}
        )

        return Response({
            'success': True,
            'mensaje': 'Reporte Excel generado exitosamente',
            'reporte': reporte_serializer.data
        })

    except Exception as e:
        return Response({
            'success': False,
            'error': f'Error al generar reporte: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([PuedeDescargarReporte])
def descargar_reporte_view(request, reporte_id):
    """
    Vista para descargar un reporte generado
    """
    try:
        service = ReporteService(request.user)
        reporte = service.obtener_reporte(reporte_id)

        # Verificar que el archivo existe
        if not reporte.tiene_archivo:
            return Response(
                {'error': 'El archivo no está disponible'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Preparar respuesta
        content_type = service.obtener_content_type(reporte.tipo_reporte)

        response = HttpResponse(
            reporte.archivo_generado.read(),
            content_type=content_type
        )

        filename = f"{reporte.titulo}_{timezone.now().strftime('%Y%m%d')}.{reporte.tipo_reporte}"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        return response

    except ReporteGenerado.DoesNotExist:
        return Response(
            {'error': 'Reporte no encontrado'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': f'Error al descargar reporte: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([PuedeGenerarGraficos])  # ✅ PÚBLICO - Invitados, funcionarios y admins
def generar_grafico_view(request):
    """
    Vista para generar gráficos
    PÚBLICO - Todos pueden generar gráficos basados en archivos del historial
    """
    try:
        tipo_grafico = request.data.get('tipo_grafico', 'bar')
        titulo = request.data.get('titulo', 'Gráfico')
        filtros = request.data.get('filtros', {})
        formato = request.data.get('formato', 'json')

        # Crear servicio y generar gráfico
        service = GraficoService()
        datos_grafico = service.generar_grafico(
            tipo_grafico=tipo_grafico,
            filtros=filtros,
            titulo=titulo,
            formato=formato
        )

        return Response({
            'success': True,
            **datos_grafico
        })

    except Exception as e:
        return Response({
            'success': False,
            'error': f'Error al generar gráfico: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ConfiguracionGraficoListCreateView(generics.ListCreateAPIView):
    """
    Vista para listar y crear configuraciones de gráficos
    """
    serializer_class = ConfiguracionGraficoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ConfiguracionGrafico.objects.filter(
            usuario_creador=self.request.user
        ).order_by('-fecha_creacion')

    def perform_create(self, serializer):
        serializer.save(usuario_creador=self.request.user)


class ConfiguracionGraficoDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Vista para ver, actualizar y eliminar configuraciones de gráficos
    """
    serializer_class = ConfiguracionGraficoSerializer
    permission_classes = [PuedeGestionarConfiguracionGrafico]

    def get_queryset(self):
        return ConfiguracionGrafico.objects.filter(
            usuario_creador=self.request.user
        )


@api_view(['POST'])
@permission_classes([PuedeExportarDatos])
def exportar_datos_view(request):
    """
    Vista para exportar datos filtrados
    """
    serializer = ExportarDatosSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        formato = serializer.validated_data.get('formato', 'excel')
        filtros = serializer.validated_data.get('filtros', {})
        incluir_metadatos = serializer.validated_data.get('incluir_metadatos', True)

        # Crear servicio y exportar
        service = ExportacionService(request.user)
        archivo, content_type, extension = service.exportar_datos(
            formato=formato,
            filtros=filtros,
            incluir_metadatos=incluir_metadatos
        )

        # Preparar respuesta
        response = HttpResponse(
            archivo.read(),
            content_type=content_type
        )

        filename = f"exportacion_{timezone.now().strftime('%Y%m%d_%H%M%S')}.{extension}"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        return response

    except Exception as e:
        return Response({
            'error': f'Error al exportar datos: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def estadisticas_reportes_view(request):
    """
    Vista para obtener estadísticas de reportes
    """
    try:
        service = ReporteService(request.user)
        estadisticas = service.obtener_estadisticas()

        serializer = EstadisticasReportesSerializer(estadisticas)
        return Response(serializer.data)

    except Exception as e:
        return Response({
            'error': f'Error al obtener estadísticas: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_data_view(request):
    """
    Vista para obtener datos del dashboard
    """
    try:
        service = ReporteService(request.user)
        datos = service.obtener_datos_dashboard()

        serializer = DashboardDataSerializer(datos)
        return Response(serializer.data)

    except Exception as e:
        return Response({
            'error': f'Error al obtener datos del dashboard: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)