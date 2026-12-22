from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path('sign_in', views.LoginView.as_view(), name='login'),
    path('sign_out', LogoutView.as_view(next_page='login'), name='logout'),
    path('sign_up', views.sign_up, name='sign_up'),
    path('edit', views.edit_account, name='account'),
    path('cancel', views.delete_account, name='delete_account'),
    path('password/new', views.PasswordResetView.as_view(), name='password_reset'),
    path('password/edit/<uidb64>/<token>', views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
]
