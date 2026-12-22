from django.urls import include, path

urlpatterns = [
    path('i18n/', include('django.conf.urls.i18n')),
    path('users/', include('accounts.urls')),
    path('', include('hotels.urls')),
    path('', include('planner.urls')),
    path('', include('reports.urls')),
    path('', include('orders.urls')),
]
