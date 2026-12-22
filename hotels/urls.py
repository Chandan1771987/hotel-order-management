from django.urls import path

from . import views

urlpatterns = [
    path('setup', views.setup, name='setup'),
    path('admin/settings', views.edit, name='hotel_settings'),
]
