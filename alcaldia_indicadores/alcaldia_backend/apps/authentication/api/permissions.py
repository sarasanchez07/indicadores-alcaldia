from rest_framework.permissions import BasePermission


class EsAdministrador(BasePermission):
    """
    Permiso para verificar si el usuario es administrador
    """
    message = 'Solo los administradores pueden realizar esta acción'

    def has_permission(self, request, view):
        return (
            request.user and
            request.user.is_authenticated and
            request.user.role == 'admin'
        )


class EsFuncionario(BasePermission):
    """
    Permiso para verificar si el usuario es funcionario
    """
    message = 'Solo los funcionarios pueden realizar esta acción'

    def has_permission(self, request, view):
        return (
            request.user and
            request.user.is_authenticated and
            request.user.role == 'funcionario'
        )


class EsPropietarioOAdmin(BasePermission):
    """
    Permiso para verificar si el usuario es el propietario del objeto o admin
    """
    message = 'Solo el propietario o un administrador puede realizar esta acción'

    def has_object_permission(self, request, view, obj):
        # Admins tienen acceso total
        if request.user.role == 'admin':
            return True

        # El usuario debe ser el propietario
        return obj == request.user or obj.id == request.user.id


class PuedeGestionarUsuarios(BasePermission):
    """
    Permiso para gestionar usuarios (crear, editar, eliminar)
    """
    message = 'No tienes permiso para gestionar usuarios'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # Solo admins pueden gestionar usuarios
        return request.user.role == 'admin'

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        # Admins tienen acceso total
        if request.user.role == 'admin':
            return True

        # Nadie puede eliminar su propia cuenta desde la API
        if request.method == 'DELETE' and obj.id == request.user.id:
            return False

        return False