from django.db import transaction
from django.core.exceptions import ValidationError
from apps.authentication.models import CustomUser
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class UserService:
    """
    Servicio para manejar la lógica de gestión de usuarios
    """

    @staticmethod
    @transaction.atomic
    def create_user(data: Dict) -> Tuple[bool, Optional[CustomUser], Optional[str]]:
        """
        Crea un nuevo usuario

        Returns:
            Tuple[bool, Optional[CustomUser], Optional[str]]: (éxito, usuario, error)
        """
        try:
            # Normalizar datos
            email = data.get('email', '').lower().strip()
            username = data.get('username') or email
            password = data.pop('password', None)
            data.pop('password_confirm', None)  # Remover confirmación

            if not password:
                return False, None, 'La contraseña es requerida'

            # Verificar duplicados
            if CustomUser.objects.filter(email=email).exists():
                return False, None, 'El email ya está registrado'

            if CustomUser.objects.filter(username=username).exists():
                return False, None, 'El nombre de usuario ya está registrado'

            # Crear usuario
            user = CustomUser.objects.create(
                email=email,
                username=username,
                **data
            )
            user.set_password(password)
            user.save()

            logger.info(f'Usuario creado: {user.email}')
            return True, user, None

        except ValidationError as e:
            logger.error(f'Error de validación al crear usuario: {str(e)}')
            return False, None, str(e)

        except Exception as e:
            logger.error(f'Error al crear usuario: {str(e)}')
            return False, None, f'Error al crear usuario: {str(e)}'

    @staticmethod
    @transaction.atomic
    def update_user(
            user: CustomUser,
            data: Dict,
            requester: Optional[CustomUser] = None
    ) -> Tuple[bool, Optional[CustomUser], Optional[str]]:
        """
        Actualiza un usuario existente

        Returns:
            Tuple[bool, Optional[CustomUser], Optional[str]]: (éxito, usuario, error)
        """
        try:
            # Verificar permisos
            if requester and not requester.is_admin() and requester.id != user.id:
                return False, None, 'No tienes permiso para editar este usuario'

            # Manejar cambio de contraseña
            password = data.pop('password', None)
            data.pop('password_confirm', None)

            # Actualizar campos
            for field, value in data.items():
                if hasattr(user, field):
                    setattr(user, field, value)

            user.full_clean()
            user.save()

            # Cambiar contraseña si se proporcionó
            if password:
                user.set_password(password)
                user.save(update_fields=['password'])

            logger.info(f'Usuario actualizado: {user.email}')
            return True, user, None

        except ValidationError as e:
            logger.error(f'Error de validación al actualizar usuario: {str(e)}')
            return False, None, str(e)

        except Exception as e:
            logger.error(f'Error al actualizar usuario: {str(e)}')
            return False, None, f'Error al actualizar usuario: {str(e)}'

    @staticmethod
    @transaction.atomic
    def delete_user(
            user: CustomUser,
            requester: CustomUser
    ) -> Tuple[bool, Optional[str]]:
        """
        Elimina un usuario (soft delete)

        Returns:
            Tuple[bool, Optional[str]]: (éxito, error)
        """
        try:
            # Verificar permisos
            if not requester.is_admin():
                return False, 'Solo los administradores pueden eliminar usuarios'

            # No permitir auto-eliminación
            if user.id == requester.id:
                return False, 'No puedes eliminar tu propia cuenta'

            # Soft delete
            user.activo = False
            user.is_active = False
            user.save(update_fields=['activo', 'is_active'])

            logger.info(f'Usuario eliminado: {user.email}')
            return True, None

        except Exception as e:
            logger.error(f'Error al eliminar usuario: {str(e)}')
            return False, f'Error al eliminar usuario: {str(e)}'

    @staticmethod
    def get_user_by_id(user_id: int) -> Optional[CustomUser]:
        """
        Obtiene un usuario por ID
        """
        try:
            return CustomUser.objects.get(id=user_id)
        except CustomUser.DoesNotExist:
            return None

    @staticmethod
    def get_user_by_email(email: str) -> Optional[CustomUser]:
        """
        Obtiene un usuario por email
        """
        try:
            return CustomUser.objects.get(email=email.lower().strip())
        except CustomUser.DoesNotExist:
            return None

    @staticmethod
    def get_all_users(
            role: Optional[str] = None,
            activo: Optional[bool] = None,
            dependencia: Optional[str] = None
    ) -> List[CustomUser]:
        """
        Obtiene todos los usuarios con filtros opcionales
        """
        queryset = CustomUser.objects.all()

        if role:
            queryset = queryset.filter(role=role)

        if activo is not None:
            queryset = queryset.filter(activo=activo)

        if dependencia:
            queryset = queryset.filter(dependencia__icontains=dependencia)

        return queryset.order_by('-date_joined')

    @staticmethod
    def get_user_statistics() -> Dict:
        """
        Obtiene estadísticas de usuarios
        """
        try:
            total = CustomUser.objects.count()
            activos = CustomUser.objects.filter(activo=True).count()
            admins = CustomUser.objects.filter(role='admin').count()
            funcionarios = CustomUser.objects.filter(role='funcionario').count()

            dependencias = CustomUser.objects.exclude(
                dependencia__isnull=True
            ).exclude(
                dependencia=''
            ).values_list('dependencia', flat=True).distinct().count()

            return {
                'total_usuarios': total,
                'usuarios_activos': activos,
                'usuarios_inactivos': total - activos,
                'administradores': admins,
                'funcionarios': funcionarios,
                'dependencias_unicas': dependencias
            }

        except Exception as e:
            logger.error(f'Error al obtener estadísticas: {str(e)}')
            return {}

    @staticmethod
    @transaction.atomic
    def activate_user(user: CustomUser) -> Tuple[bool, Optional[str]]:
        """
        Activa un usuario desactivado
        """
        try:
            user.activo = True
            user.is_active = True
            user.save(update_fields=['activo', 'is_active'])

            logger.info(f'Usuario activado: {user.email}')
            return True, None

        except Exception as e:
            logger.error(f'Error al activar usuario: {str(e)}')
            return False, f'Error al activar usuario: {str(e)}'

    @staticmethod
    @transaction.atomic
    def deactivate_user(user: CustomUser) -> Tuple[bool, Optional[str]]:
        """
        Desactiva un usuario
        """
        try:
            user.activo = False
            user.is_active = False
            user.save(update_fields=['activo', 'is_active'])

            logger.info(f'Usuario desactivado: {user.email}')
            return True, None

        except Exception as e:
            logger.error(f'Error al desactivar usuario: {str(e)}')
            return False, f'Error al desactivar usuario: {str(e)}'