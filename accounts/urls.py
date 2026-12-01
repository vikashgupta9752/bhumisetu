from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.BhoomiLoginView.as_view(), name='login'),
    path('logout/', views.BhoomiLogoutView.as_view(), name='logout'),
    path('register/', views.register_landowner, name='register'),
    path('profile/', views.profile_view, name='profile'),
    path('users/', views.user_list, name='user_list'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/<int:pk>/edit/', views.user_edit, name='user_edit'),
    path('departments/', views.department_list, name='department_list'),
    path('departments/create/', views.department_create, name='department_create'),
    path('departments/<int:pk>/edit/', views.department_edit, name='department_edit'),
    path('departments/<int:pk>/delete/', views.department_delete, name='department_delete'),
]

