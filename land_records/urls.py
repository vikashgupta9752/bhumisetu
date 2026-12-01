from django.urls import path
from . import views

app_name = 'land_records'

urlpatterns = [
    path('parcels/', views.parcel_list, name='parcel_list'),
    path('parcels/create/', views.parcel_create, name='parcel_create'),
    path('parcels/<int:pk>/', views.parcel_detail, name='parcel_detail'),
    path('parcels/<int:pk>/edit/', views.parcel_edit, name='parcel_edit'),
    path('parcels/<int:pk>/delete/', views.parcel_delete, name='parcel_delete'),
    path('landowners/', views.landowner_list, name='landowner_list'),
    path('landowners/create/', views.landowner_create, name='landowner_create'),
    path('landowners/<int:pk>/', views.landowner_detail, name='landowner_detail'),
    path('landowners/<int:pk>/edit/', views.landowner_edit, name='landowner_edit'),
    path('landowners/<int:pk>/delete/', views.landowner_delete, name='landowner_delete'),
]

