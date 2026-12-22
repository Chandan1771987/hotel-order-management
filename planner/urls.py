from django.urls import path

from . import views

urlpatterns = [
    path('admin/planner', views.planner, name='planner'),
    path('admin/planner.csv', views.planner_csv, name='planner_csv'),
]
