from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.core.paginator import Paginator

from ..models import ArchivoExcel, RegistroDato
from .serializers import (
    ArchivoExcelSerializer,
    ArchivoExcelListSerializer,
    RegistroDatoSerializer,
    FiltroSerializer,
    EstadisticasSerializer,
    GraficoSerializer,
    CargaMasivaSerializer,
    ColumnaSerializer
)
from .permissions import (
    PuedeSubirArchivos,
    PuedeEliminarArchivos,
    PuedeEditarArchivo
)


# ========== GESTIÓN DE ARCHIVOS ==========

class ArchivoExcelListCreateView(generics.ListCreateAPIView):
    """
    Vista para listar y crear archivos Excel
    GET: Público (invitados, funcionarios, admins)
    POST: Solo autenticados (funcionarios y admins)
    """
    queryset = ArchivoExcel.objects.all()
    permission_classes = [PuedeSubirArchivos]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ArchivoExcelSerializer
        return ArchivoExcelListSerializer

    def get_queryset(self):
        queryset = ArchivoExcel.objects.select_related('usuario_subida').all()

        # Filtros opcionales
        anio = self.request.query_params.get('anio')
        dependencia = self.request.query_params.get('dependencia')
        usuario = self.request.query_params.get('usuario')
        procesado = self.request.query_params.get('procesado')

        if anio:
            queryset = queryset.filter(anio=anio)
        if dependencia:
            queryset = queryset.filter(dependencia__icontains=dependencia)
        if usuario:
            queryset = queryset.filter(usuario_subida_id=usuario)
        if procesado is not None:
            queryset = queryset.filter(procesado=procesado.lower() == 'true')

        return queryset.order_by('-fecha_subida')

    def perform_create(self, serializer):
        """Se ejecuta desde el servicio en la siguiente versión"""
        serializer.save(usuario_subida=self.request.user)


class ArchivoExcelDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Vista para ver, actualizar y eliminar archivos Excel
    GET: Público (todos pueden ver)
    PUT/PATCH: Solo propietario o admin
    DELETE: Solo propietario o admin
    """
    queryset = ArchivoExcel.objects.all()
    serializer_class = ArchivoExcelSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        elif self.request.method == 'DELETE':
            return [IsAuthenticated(), PuedeEliminarArchivos()]
        else:
            return [IsAuthenticated(), PuedeEditarArchivo()]


# ========== GESTIÓN DE REGISTROS ==========

class RegistroDatoListView(generics.ListAPIView):
    """
    Vista para listar registros de datos
    Público: Todos pueden ver
    """
    serializer_class = RegistroDatoSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = RegistroDato.objects.select_related('archivo').all()

        # Aplicar filtros básicos
        archivo_id = self.request.query_params.get('archivo_id')
        anio = self.request.query_params.get('anio')
        dependencia = self.request.query_params.get('dependencia')
        indicador = self.request.query_params.get('indicador')

        if archivo_id:
            queryset = queryset.filter(archivo_id=archivo_id)
        if anio:
            queryset = queryset.filter(anio=anio)
        if dependencia:
            queryset = queryset.filter(dependencia__icontains=dependencia)
        if indicador:
            queryset = queryset.filter(indicador__icontains=indicador)

        return queryset.order_by('archivo', 'numero_fila')


# ========== ESTADÍSTICAS ==========

@api_view(['GET'])
@permission_classes([AllowAny])
def estadisticas_view(request):
    """
    Vista para obtener estadísticas generales
    Público: Todos pueden ver
    """
    # Se moverá al servicio en la siguiente iteración
    from apps.archivos.services.estadisticas_service import EstadisticasService

    try:
        stats = EstadisticasService.obtener_estadisticas_generales()
        serializer = EstadisticasSerializer(stats)
        return Response(serializer.data)
    except Exception as e:
        return Response(
            {'error': f'Error al obtener estadísticas: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def resumen_archivo_view(request, archivo_id):
    """
    Vista para obtener resumen de un archivo específico
    Público: Todos pueden ver
    """
    from apps.archivos.services.estadisticas_service import EstadisticasService

    try:
        resumen = EstadisticasService.resumen_archivo(archivo_id)
        return Response(resumen)
    except ArchivoExcel.DoesNotExist:
        return Response(
            {'error': 'Archivo no encontrado'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        return Response(
            {'error': f'Error al obtener resumen: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ========== VALORES ÚNICOS ==========

@api_view(['GET'])
@permission_classes([AllowAny])
def valores_unicos_view(request):
    """
    Vista para obtener valores únicos de un campo
    Público: Todos pueden ver
    """
    from apps.archivos.services.estadisticas_service import EstadisticasService

    campo = request.query_params.get('campo')
    archivo_id = request.query_params.get('archivo_id')

    if not campo:
        return Response(
            {'error': 'Debe especificar el campo'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        valores = EstadisticasService.obtener_valores_unicos(
            campo=campo,
            archivo_id=int(archivo_id) if archivo_id else None
        )
        return Response({'valores': valores})
    except Exception as e:
        return Response(
            {'error': f'Error al obtener valores únicos: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ========== GRÁFICOS ==========

@api_view(['POST'])
@permission_classes([AllowAny])
def generar_grafico_view(request):
    """
    Vista para generar datos para gráficos
    Público: Todos pueden generar gráficos
    """
    from apps.archivos.services.estadisticas_service import EstadisticasService

    serializer = GraficoSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    try:
        tipo_grafico = serializer.validated_data['tipo_grafico']
        filtros = serializer.validated_data.get('filtros', {})

        # Generar datos para el gráfico
        datos_grafico = EstadisticasService.datos_para_grafico(tipo_grafico, filtros)

        return Response(datos_grafico)
    except Exception as e:
        return Response({
            'error': f'Error al generar gráfico: {str(e)}',
            'labels': [],
            'values': [],
            'title': 'Error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ========== CARGA MASIVA ==========

@api_view(['POST'])
@permission_classes([IsAuthenticated, PuedeSubirArchivos])
def carga_masiva_view(request):
    """
    Vista para carga masiva de archivos
    Solo autenticados (funcionarios y admins)
    """
    from apps.archivos.services.archivo_service import ArchivoService

    serializer = CargaMasivaSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    try:
        archivos = serializer.validated_data['archivos']
        descripcion = serializer.validated_data.get('descripcion_general', '')

        # Procesar archivos usando el servicio
        resultado = ArchivoService.procesar_carga_masiva(
            archivos=archivos,
            usuario=request.user,
            descripcion=descripcion
        )

        return Response(resultado)
    except Exception as e:
        return Response(
            {'error': f'Error en carga masiva: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ========== COLUMNAS DISPONIBLES ==========

@api_view(['GET'])
@permission_classes([AllowAny])
def columnas_disponibles_view(request):
    """
    Vista para obtener columnas disponibles de un archivo
    Público: Todos pueden ver
    """
    from apps.archivos.services.archivo_service import ArchivoService

    try:
        archivo_id = request.query_params.get('archivo_id')

        if archivo_id:
            archivo = ArchivoExcel.objects.filter(id=archivo_id).first()
        else:
            # Si no hay archivo_id y el usuario está autenticado,
            # usar el último archivo del usuario
            if request.user and request.user.is_authenticated:
                archivo = ArchivoExcel.objects.filter(
                    usuario_subida=request.user
                ).order_by('-fecha_subida').first()
            else:
                # Para invitados, usar el último archivo en general
                archivo = ArchivoExcel.objects.order_by('-fecha_subida').first()

        if not archivo:
            return Response({
                'error': 'No hay archivos disponibles',
                'columnas': [],
                'total_columnas': 0,
                'total_filas': 0
            }, status=status.HTTP_404_NOT_FOUND)

        # Si el archivo no tiene columnas, procesarlo
        if not archivo.columnas_disponibles:
            success, message = ArchivoService.procesar_archivo(archivo)
            if not success:
                return Response({
                    'error': message,
                    'columnas': [],
                    'total_columnas': 0,
                    'total_filas': 0
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        response_data = {
            'columnas': archivo.columnas_disponibles or [],
            'total_columnas': archivo.total_columnas or 0,
            'total_filas': archivo.total_filas or 0,
            'archivo_id': archivo.id,
            'nombre_archivo': archivo.nombre_archivo
        }

        return Response(response_data)
    except Exception as e:
        return Response({
            'error': f'Error al obtener columnas: {str(e)}',
            'columnas': [],
            'total_columnas': 0,
            'total_filas': 0
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ========== BÚSQUEDA AVANZADA ==========

@api_view(['POST'])
@permission_classes([AllowAny])
def buscar_registros_view(request):
    """
    Vista para búsqueda avanzada de registros
    Público: Todos pueden buscar
    """
    from apps.archivos.services.estadisticas_service import EstadisticasService

    try:
        termino = request.data.get('termino', '')
        filtros = request.data.get('filtros', {})
        page = int(request.data.get('page', 1))
        page_size = int(request.data.get('page_size', 20))

        # Buscar usando el servicio
        resultado = EstadisticasService.buscar_registros(
            termino=termino,
            filtros=filtros,
            page=page,
            page_size=page_size
        )

        return Response(resultado)
    except Exception as e:
        return Response(
            {'error': f'Error en búsqueda: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )