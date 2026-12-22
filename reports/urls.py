from django.urls import path

from . import views

urlpatterns = [
    path('admin', views.dashboard, name='dashboard'),
    path('admin/users', views.staff, name='staff'),
    path('admin/users/<int:pk>', views.staff_update, name='staff_update'),
]
