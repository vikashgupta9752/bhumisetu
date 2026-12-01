from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('dashboard.urls')),
    path('accounts/', include('accounts.urls')),
    path('projects/', include('projects.urls')),
    path('land-records/', include('land_records.urls')),
    path('applications/', include('applications.urls')),
    path('compensation/', include('compensation.urls')),
    path('grievances/', include('grievances.urls')),
    path('notifications/', include('notifications.urls')),
]
