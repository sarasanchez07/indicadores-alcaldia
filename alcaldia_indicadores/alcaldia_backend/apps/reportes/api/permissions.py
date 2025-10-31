from rest_framework.permissions import BasePermission, AllowAny


class PuedeGenerarReportes(BasePermission):
    """
    Permiso para generar reportes
    Solo usuarios autenticados (admin y funcionarios)
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated


class PuedeGenerarGraficos(BasePermission):
    """
    Permiso para generar gráficos
    PÚBLICO - Todos pueden generar gráficos (incluyendo invitados)
    """

    def has_permission(self, request, view):
        return True  # Acceso público para todos


class PuedeEliminarReporte(BasePermission):
    """
    Permiso para eliminar reportes
    Solo el creador del reporte o un admin
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admin puede eliminar cualquier reporte
        if request.user.role == 'admin':
            return True

        # El creador puede eliminar su propio reporte
        return obj.usuario_generador == request.user


class PuedeExportarDatos(BasePermission):
    """
    Permiso para exportar datos
    Solo usuarios autenticados
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated


class PuedeVerReporte(BasePermission):
    """
    Permiso para ver reportes
    El creador o admin pueden ver el reporte
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admin puede ver cualquier reporte
        if request.user.role == 'admin':
            return True

        # El creador puede ver su propio reporte
        return obj.usuario_generador == request.user


class PuedeDescargarReporte(BasePermission):
    """
    Permiso para descargar reportes
    El creador o admin pueden descargar
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admin puede descargar cualquier reporte
        if request.user.role == 'admin':
            return True

        # El creador puede descargar su propio reporte
        return obj.usuario_generador == request.user


class PuedeGestionarConfiguracionGrafico(BasePermission):
    """
    Permiso para gestionar configuraciones de gráficos
    Solo el creador puede editar/eliminar su configuración
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admin puede gestionar cualquier configuración
        if request.user.role == 'admin':
            return True

        # El creador puede gestionar su propia configuración
        return obj.usuario_creador == request.user