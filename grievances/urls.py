from django.urls import path
from . import views

app_name = 'grievances'

urlpatterns = [
    path('', views.grievance_list, name='list'),
    path('submit/', views.grievance_create, name='create'),
    path('<int:pk>/', views.grievance_detail, name='detail'),
]

