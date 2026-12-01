from django.urls import path
from . import views

app_name = 'compensation'

urlpatterns = [
    path('', views.compensation_list, name='list'),
    path('create/', views.compensation_create, name='create'),
    path('<int:pk>/', views.compensation_detail, name='detail'),
    path('<int:pk>/update/', views.compensation_update, name='update'),
]

