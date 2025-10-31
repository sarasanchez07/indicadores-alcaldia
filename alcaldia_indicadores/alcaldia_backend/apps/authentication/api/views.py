from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.exceptions import PermissionDenied

from apps.authentication.models import CustomUser
from apps.authentication.api.serializers import (
    CustomTokenObtainPairSerializer,
    UserSerializer,
    UserCreateSerializer,
    UserUpdateSerializer,
    ChangePasswordSerializer
)
from apps.authentication.api.permissions import (
    EsAdministrador,
    EsPropietarioOAdmin,
    PuedeGestionarUsuarios
)
from apps.authentication.services.auth_service import AuthService
from apps.authentication.services.user_service import UserService


# ========== AUTENTICACIÓN ==========

class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Vista para login con JWT
    """
    serializer_class = CustomTokenObtainPairSerializer


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """
    Vista para cerrar sesión
    """
    refresh_token = request.data.get('refresh_token')

    success, error = AuthService.logout(refresh_token)

    if success:
        return Response({'message': 'Sesión cerrada exitosamente'})

    return Response(
        {'error': error or 'Error al cerrar sesión'},
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_info_view(request):
    """
    Vista para obtener información del usuario actual
    """
    serializer = UserSerializer(request.user)
    return Response(serializer.data)


# ========== GESTIÓN DE USUARIOS ==========

class UserListView(generics.ListAPIView):
    """
    Vista para listar usuarios (solo admins)
    """
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, EsAdministrador]

    def get_queryset(self):
        role = self.request.query_params.get('role')
        activo = self.request.query_params.get('activo')
        dependencia = self.request.query_params.get('dependencia')

        # Convertir string a bool si existe
        if activo is not None:
            activo = activo.lower() == 'true'

        return UserService.get_all_users(
            role=role,
            activo=activo,
            dependencia=dependencia
        )


class UserCreateView(generics.CreateAPIView):
    """
    Vista para crear usuarios (solo admins)
    """
    serializer_class = UserCreateSerializer
    permission_classes = [IsAuthenticated, PuedeGestionarUsuarios]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Usar el servicio para crear usuario
        success, user, error = UserService.create_user(serializer.validated_data)

        if not success:
            return Response(
                {'error': error},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Serializar respuesta
        response_serializer = UserSerializer(user)
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Vista para ver, actualizar y eliminar usuarios
    """
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, EsPropietarioOAdmin]

    def get_queryset(self):
        if self.request.user.is_admin():
            return CustomUser.objects.all()
        return CustomUser.objects.filter(id=self.request.user.id)

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return UserUpdateSerializer
        return UserSerializer

    def update(self, request, *args, **kwargs):
        user = self.get_object()
        serializer = self.get_serializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        # Usar el servicio para actualizar
        success, updated_user, error = UserService.update_user(
            user=user,
            data=serializer.validated_data,
            requester=request.user
        )

        if not success:
            return Response(
                {'error': error},
                status=status.HTTP_400_BAD_REQUEST
            )

        response_serializer = UserSerializer(updated_user)
        return Response(response_serializer.data)

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()

        # Usar el servicio para eliminar
        success, error = UserService.delete_user(
            user=user,
            requester=request.user
        )

        if not success:
            return Response(
                {'error': error},
                status=status.HTTP_403_FORBIDDEN
            )

        return Response(
            {'message': 'Usuario eliminado exitosamente'},
            status=status.HTTP_204_NO_CONTENT
        )


# ========== PERFIL DEL USUARIO ==========

class ProfileView(generics.RetrieveUpdateAPIView):
    """
    Vista para ver y actualizar el perfil del usuario actual
    """
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return UserUpdateSerializer
        return UserSerializer

    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        # Usar el servicio para actualizar
        success, user, error = UserService.update_user(
            user=request.user,
            data=serializer.validated_data,
            requester=request.user
        )

        if not success:
            return Response(
                {'error': error},
                status=status.HTTP_400_BAD_REQUEST
            )

        response_serializer = UserSerializer(user)
        return Response(response_serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password_view(request):
    """
    Vista para cambiar contraseña
    """
    serializer = ChangePasswordSerializer(
        data=request.data,
        context={'request': request}
    )

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    # Usar el servicio para cambiar contraseña
    success, error = AuthService.change_password(
        user=request.user,
        old_password=serializer.validated_data['old_password'],
        new_password=serializer.validated_data['new_password']
    )

    if not success:
        return Response(
            {'error': error},
            status=status.HTTP_400_BAD_REQUEST
        )

    return Response({'message': 'Contraseña actualizada exitosamente'})


# ========== ESTADÍSTICAS (ADMIN) ==========

@api_view(['GET'])
@permission_classes([IsAuthenticated, EsAdministrador])
def dashboard_stats_view(request):
    """
    Vista para obtener estadísticas del dashboard
    """
    stats = UserService.get_user_statistics()
    return Response(stats)


@api_view(['POST'])
@permission_classes([IsAuthenticated, EsAdministrador])
def activate_user_view(request, user_id):
    """
    Vista para activar un usuario
    """
    user = UserService.get_user_by_id(user_id)

    if not user:
        return Response(
            {'error': 'Usuario no encontrado'},
            status=status.HTTP_404_NOT_FOUND
        )

    success, error = UserService.activate_user(user)

    if not success:
        return Response(
            {'error': error},
            status=status.HTTP_400_BAD_REQUEST
        )

    return Response({'message': 'Usuario activado exitosamente'})


@api_view(['POST'])
@permission_classes([IsAuthenticated, EsAdministrador])
def deactivate_user_view(request, user_id):
    """
    Vista para desactivar un usuario
    """
    user = UserService.get_user_by_id(user_id)

    if not user:
        return Response(
            {'error': 'Usuario no encontrado'},
            status=status.HTTP_404_NOT_FOUND
        )

    success, error = UserService.deactivate_user(user)

    if not success:
        return Response(
            {'error': error},
            status=status.HTTP_400_BAD_REQUEST
        )

    return Response({'message': 'Usuario desactivado exitosamente'})