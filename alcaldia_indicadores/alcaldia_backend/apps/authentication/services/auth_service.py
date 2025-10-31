from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken
from apps.authentication.models import CustomUser
from typing import Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class AuthService:
    """
    Servicio para manejar la lógica de autenticación
    """

    @staticmethod
    def login(email: str, password: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
        """
        Autentica un usuario y retorna tokens

        Returns:
            Tuple[bool, Optional[Dict], Optional[str]]: (éxito, tokens, error)
        """
        try:
            # Normalizar email
            email = email.lower().strip()

            # Autenticar usuario
            user = authenticate(username=email, password=password)

            if not user:
                return False, None, 'Credenciales inválidas'

            # Verificar que el usuario esté activo
            if not user.is_active:
                return False, None, 'Cuenta desactivada'

            if not user.activo:
                return False, None, 'Usuario inactivo. Contacte al administrador'

            # Generar tokens
            refresh = RefreshToken.for_user(user)

            tokens = {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'full_name': user.get_full_name(),
                    'role': user.role,
                    'dependencia': user.dependencia
                }
            }

            logger.info(f'Usuario {user.email} inició sesión exitosamente')
            return True, tokens, None

        except Exception as e:
            logger.error(f'Error en login: {str(e)}')
            return False, None, f'Error al iniciar sesión: {str(e)}'

    @staticmethod
    def logout(refresh_token: str) -> Tuple[bool, Optional[str]]:
        """
        Cierra la sesión del usuario agregando el token a la blacklist

        Returns:
            Tuple[bool, Optional[str]]: (éxito, error)
        """
        try:
            if not refresh_token:
                return False, 'Token de refresco requerido'

            token = RefreshToken(refresh_token)
            token.blacklist()

            logger.info('Sesión cerrada exitosamente')
            return True, None

        except Exception as e:
            logger.error(f'Error en logout: {str(e)}')
            return False, f'Error al cerrar sesión: {str(e)}'

    @staticmethod
    def change_password(
            user: CustomUser,
            old_password: str,
            new_password: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Cambia la contraseña del usuario

        Returns:
            Tuple[bool, Optional[str]]: (éxito, error)
        """
        try:
            # Verificar contraseña actual
            if not user.check_password(old_password):
                return False, 'Contraseña actual incorrecta'

            # Validar nueva contraseña
            if len(new_password) < 8:
                return False, 'La contraseña debe tener al menos 8 caracteres'

            if not any(char.isdigit() for char in new_password):
                return False, 'La contraseña debe contener al menos un número'

            if not any(char.isupper() for char in new_password):
                return False, 'La contraseña debe contener al menos una mayúscula'

            # Cambiar contraseña
            user.set_password(new_password)
            user.save(update_fields=['password'])

            logger.info(f'Contraseña cambiada para usuario {user.email}')
            return True, None

        except Exception as e:
            logger.error(f'Error al cambiar contraseña: {str(e)}')
            return False, f'Error al cambiar contraseña: {str(e)}'

    @staticmethod
    def reset_password(user: CustomUser, new_password: str) -> Tuple[bool, Optional[str]]:
        """
        Resetea la contraseña del usuario (solo para admins)

        Returns:
            Tuple[bool, Optional[str]]: (éxito, error)
        """
        try:
            # Validar nueva contraseña
            if len(new_password) < 8:
                return False, 'La contraseña debe tener al menos 8 caracteres'

            user.set_password(new_password)
            user.save(update_fields=['password'])

            logger.info(f'Contraseña reseteada para usuario {user.email}')
            return True, None

        except Exception as e:
            logger.error(f'Error al resetear contraseña: {str(e)}')
            return False, f'Error al resetear contraseña: {str(e)}'

    @staticmethod
    def verify_token(token: str) -> Tuple[bool, Optional[CustomUser], Optional[str]]:
        """
        Verifica si un token es válido

        Returns:
            Tuple[bool, Optional[CustomUser], Optional[str]]: (válido, usuario, error)
        """
        try:
            from rest_framework_simplejwt.authentication import JWTAuthentication

            jwt_auth = JWTAuthentication()
            validated_token = jwt_auth.get_validated_token(token)
            user = jwt_auth.get_user(validated_token)

            return True, user, None

        except Exception as e:
            logger.error(f'Error al verificar token: {str(e)}')
            return False, None, 'Token inválido o expirado'