from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.exceptions import ValidationError


class CustomUser(AbstractUser):
    """
    Modelo de usuario personalizado con roles para la alcaldía
    """
    ROLE_CHOICES = [
        ('admin', 'Súper Usuario'),
        ('funcionario', 'Funcionario'),
    ]

    email = models.EmailField(unique=True, db_index=True)
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='funcionario',
        db_index=True
    )
    dependencia = models.CharField(max_length=200, blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    # Usar email como campo de login
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
        db_table = 'auth_usuarios'
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['role']),
            models.Index(fields=['activo']),
        ]

    def __str__(self):
        return f"{self.get_full_name()} ({self.email})"

    # ✨ MÉTODOS HELPER
    def is_admin(self):
        """Verifica si el usuario es administrador"""
        return self.role == 'admin'

    def is_funcionario(self):
        """Verifica si el usuario es funcionario"""
        return self.role == 'funcionario'

    def has_perm(self, perm, obj=None):
        """Admins tienen todos los permisos"""
        if self.is_admin():
            return True
        return super().has_perm(perm, obj)

    def clean(self):
        """Validaciones personalizadas"""
        super().clean()
        if self.role == 'funcionario' and not self.dependencia:
            raise ValidationError({
                'dependencia': 'Los funcionarios deben tener una dependencia asignada'
            })

    def get_display_name(self):
        """Retorna el nombre completo o email si no hay nombre"""
        full_name = self.get_full_name()
        return full_name if full_name else self.email

    @property
    def is_active_user(self):
        """Verifica si el usuario está activo y no está deshabilitado"""
        return self.is_active and self.activo