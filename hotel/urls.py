from django.http import HttpResponse
from django.urls import include, path

urlpatterns = [
    path('', lambda request: HttpResponse('Hotel Order Management'), name='home'),
    path('users/', include('accounts.urls')),
]
