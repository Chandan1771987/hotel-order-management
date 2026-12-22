from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path('users/', include('accounts.urls')),
    path('', include('hotels.urls')),
    path('', include('planner.urls')),
    path('', include('reports.urls')),
    path('', include('orders.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
