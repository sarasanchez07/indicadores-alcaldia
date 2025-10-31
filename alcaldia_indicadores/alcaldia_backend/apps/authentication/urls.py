from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.authentication.api.views import (
    # Autenticación
    CustomTokenObtainPairView,
    logout_view,
    user_info_view,
    change_password_view,

    # Gestión de usuarios
    UserListView,
    UserCreateView,
    UserDetailView,
    ProfileView,

    # Estadísticas y acciones
    dashboard_stats_view,
    activate_user_view,
    deactivate_user_view,
)

app_name = 'authentication'

urlpatterns = [
    # ========== AUTENTICACIÓN ==========
    path('login/', CustomTokenObtainPairView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', logout_view, name='logout'),

    # ========== PERFIL ==========
    path('user/', user_info_view, name='user_info'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('change-password/', change_password_view, name='change_password'),

    # ========== GESTIÓN DE USUARIOS (ADMIN) ==========
    path('users/', UserListView.as_view(), name='user_list'),
    path('users/create/', UserCreateView.as_view(), name='user_create'),
    path('users/<int:pk>/', UserDetailView.as_view(), name='user_detail'),

    # ========== ACCIONES DE USUARIOS ==========
    path('users/<int:user_id>/activate/', activate_user_view, name='user_activate'),
    path('users/<int:user_id>/deactivate/', deactivate_user_view, name='user_deactivate'),

    # ========== ESTADÍSTICAS (ADMIN) ==========
    path('dashboard/stats/', dashboard_stats_view, name='dashboard_stats'),
]