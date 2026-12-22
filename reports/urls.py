from django.urls import path

from . import views

urlpatterns = [
    path('admin', views.dashboard, name='dashboard'),
    path('admin/earnings', views.earnings, name='earnings'),
    path('admin/earnings.csv', views.earnings_csv, name='earnings_csv'),
    path('admin/analytics', views.analytics, name='analytics'),
    path('admin/popular_items', views.popular_items, name='popular_items'),
    path('admin/users', views.staff, name='staff'),
    path('admin/users/<int:pk>', views.staff_update, name='staff_update'),
]
