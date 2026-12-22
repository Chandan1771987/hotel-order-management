from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_not_required
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_POST

from .forms import AccountForm, LoginForm, SignUpForm
from .models import User


@method_decorator(login_not_required, name='dispatch')
class LoginView(auth_views.LoginView):
    form_class = LoginForm
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

    def dispatch(self, request, *args, **kwargs):
        if not User.objects.exists():
            return redirect('setup')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        if not form.cleaned_data['remember_me']:
            self.request.session.set_expiry(0)
        return response


@login_not_required
def sign_up(request):
    if request.user.is_authenticated:
        return redirect('home')
    if not User.objects.exists():
        return redirect('setup')
    form = SignUpForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, _('Thanks for signing up. You can log in once an admin approves your account.'))
        return redirect('login')
    return render(request, 'accounts/form.html', {'form': form, 'title': _('Sign up'), 'submit': _('Sign up')})


def edit_account(request):
    form = AccountForm(request.POST or None, instance=request.user)
    if form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, _('Your account was updated.'))
        return redirect('account')
    if form.is_bound:
        request.user.refresh_from_db()
    return render(request, 'accounts/edit.html', {'form': form})


@require_POST
def delete_account(request):
    user = request.user
    logout(request)
    user.delete()
    messages.success(request, _('Your account was cancelled.'))
    return redirect('login')


@method_decorator(login_not_required, name='dispatch')
class PasswordResetView(auth_views.PasswordResetView):
    template_name = 'accounts/form.html'
    email_template_name = 'accounts/password_reset_email.txt'
    subject_template_name = 'accounts/password_reset_subject.txt'
    success_url = reverse_lazy('login')
    extra_context = {'title': gettext_lazy('Forgot your password?'), 'submit': gettext_lazy('Send reset link')}

    def form_valid(self, form):
        messages.success(self.request, _('If that email has an account, a link to reset the password is on its way.'))
        return super().form_valid(form)


@method_decorator(login_not_required, name='dispatch')
class PasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        messages.success(self.request, _('Your password was changed. You can log in now.'))
        return super().form_valid(form)
