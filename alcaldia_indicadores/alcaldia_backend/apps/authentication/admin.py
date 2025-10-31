from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.utils.html import format_html
from .models import CustomUser


class CustomUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = CustomUser


class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('email', 'username')


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm

    list_display = (
        'email',
        'username',
        'full_name_display',
        'role_badge',
        'dependencia',
        'activo_badge',
        'date_joined'
    )
    list_filter = ('role', 'activo', 'date_joined', 'dependencia', 'is_staff')
    search_fields = ('email', 'username', 'first_name', 'last_name', 'dependencia')
    ordering = ('-date_joined',)

    fieldsets = (
        (None, {
            'fields': ('email', 'username', 'password')
        }),
        ('Información Personal', {
            'fields': ('first_name', 'last_name', 'telefono', 'dependencia')
        }),
        ('Permisos y Rol', {
            'fields': (
                'role',
                'activo',
                'is_staff',
                'is_superuser',
                'groups',
                'user_permissions'
            )
        }),
        ('Fechas Importantes', {
            'fields': ('last_login', 'date_joined'),
            'classes': ('collapse',)
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email',
                'username',
                'password1',
                'password2',
                'role',
                'dependencia',
                'first_name',
                'last_name',
                'telefono'
            ),
        }),
    )

    # ========== COLUMNAS PERSONALIZADAS ==========

    @admin.display(description='Nombre Completo')
    def full_name_display(self, obj):
        """Muestra el nombre completo o N/A"""
        full_name = obj.get_full_name()
        return full_name if full_name else '(Sin nombre)'

    @admin.display(description='Rol')
    def role_badge(self, obj):
        """Muestra el rol con color"""
        colors = {
            'admin': '#dc3545',
            'funcionario': '#28a745',
        }
        color = colors.get(obj.role, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px;">{}</span>',
            color,
            obj.get_role_display()
        )

    @admin.display(description='Estado', boolean=True)
    def activo_badge(self, obj):
        """Muestra badge de activo/inactivo"""
        return obj.activo and obj.is_active

    # ========== ACCIONES PERSONALIZADAS ==========

    actions = [
        'activar_usuarios',
        'desactivar_usuarios',
        'hacer_funcionarios',
        'hacer_administradores'
    ]

    @admin.action(description='✅ Activar usuarios seleccionados')
    def activar_usuarios(self, request, queryset):
        """Activa los usuarios seleccionados"""
        count = queryset.update(activo=True, is_active=True)
        self.message_user(
            request,
            f'{count} usuario(s) activado(s) exitosamente.'
        )

    @admin.action(description='❌ Desactivar usuarios seleccionados')
    def desactivar_usuarios(self, request, queryset):
        """Desactiva los usuarios seleccionados"""
        count = queryset.update(activo=False, is_active=False)
        self.message_user(
            request,
            f'{count} usuario(s) desactivado(s) exitosamente.'
        )

    @admin.action(description='👤 Cambiar a Funcionario')
    def hacer_funcionarios(self, request, queryset):
        """Cambia el rol a funcionario"""
        count = queryset.update(role='funcionario')
        self.message_user(
            request,
            f'{count} usuario(s) cambiado(s) a funcionario.'
        )

    @admin.action(description='⭐ Cambiar a Administrador')
    def hacer_administradores(self, request, queryset):
        """Cambia el rol a administrador"""
        count = queryset.update(role='admin', is_staff=True)
        self.message_user(
            request,
            f'{count} usuario(s) cambiado(s) a administrador.'
        )

    # ========== CONFIGURACIÓN ADICIONAL ==========

    def get_readonly_fields(self, request, obj=None):
        """Define campos de solo lectura"""
        if obj:  # Editando usuario existente
            return ('date_joined', 'last_login')
        return ()

    def save_model(self, request, obj, form, change):
        """Maneja el guardado del modelo"""
        if not change:  # Creando nuevo usuario
            # Asegurar que la contraseña esté hasheada
            if not obj.password.startswith('pbkdf2_'):
                obj.set_password(obj.password)
        super().save_model(request, obj, form, change)

    def get_queryset(self, request):
        """Optimiza las consultas"""
        qs = super().get_queryset(request)
        return qs.select_related().prefetch_related('groups', 'user_permissions')