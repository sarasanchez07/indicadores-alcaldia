from rest_framework.permissions import BasePermission, SAFE_METHODS


class PuedeSubirArchivos(BasePermission):
    """
    Permiso para subir archivos (admin y funcionario)
    """
    message = 'No tienes permiso para subir archivos'

    def has_permission(self, request, view):
        # Cualquiera puede VER archivos (GET)
        if request.method in SAFE_METHODS:
            return True

        # Solo autenticados pueden CREAR archivos (POST)
        return (
                request.user and
                request.user.is_authenticated and
                request.user.role in ['admin', 'funcionario']
        )


class PuedeEliminarArchivos(BasePermission):
    """
    Permiso para eliminar archivos (solo admin o propietario)
    """
    message = 'No tienes permiso para eliminar este archivo'

    def has_permission(self, request, view):
        # Verificar que esté autenticado
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admin puede eliminar cualquier archivo
        if request.user.role == 'admin':
            return True

        # Funcionario puede eliminar solo sus propios archivos
        if request.user.role == 'funcionario':
            return obj.usuario_subida == request.user

        return False


class PuedeEditarArchivo(BasePermission):
    """
    Permiso para editar archivos (solo propietario o admin)
    """
    message = 'Solo puedes editar tus propios archivos'

    def has_object_permission(self, request, view, obj):
        # Métodos seguros (GET, HEAD, OPTIONS) permitidos para todos
        if request.method in SAFE_METHODS:
            return True

        # Admin puede editar cualquier archivo
        if request.user.is_authenticated and request.user.role == 'admin':
            return True

        # Funcionario solo puede editar sus propios archivos
        if request.user.is_authenticated and request.user.role == 'funcionario':
            return obj.usuario_subida == request.user

        return False