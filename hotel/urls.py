from django.urls import include, path

urlpatterns = [
    path('users/', include('accounts.urls')),
    path('', include('reports.urls')),
    path('', include('orders.urls')),
]
