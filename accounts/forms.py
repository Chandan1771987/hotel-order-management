from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm
from django.contrib.auth.password_validation import validate_password
from django.utils.translation import gettext_lazy as _

from .models import User


class LoginForm(AuthenticationForm):
    remember_me = forms.BooleanField(label=_('Remember me'), required=False)

    def clean_username(self):
        return self.cleaned_data['username'].strip().lower()

    def get_invalid_login_error(self):
        user = User.objects.filter(email=self.cleaned_data.get('username')).first()
        if user and not user.can_log_in and user.check_password(self.cleaned_data.get('password')):
            if not user.is_active:
                return forms.ValidationError(_('Your account has been deactivated. Ask an admin for help.'))
            return forms.ValidationError(_('An admin needs to approve your account before you can log in.'))
        return forms.ValidationError(_('Invalid email or password.'))


class SignUpForm(BaseUserCreationForm):
    class Meta:
        model = User
        fields = ['email']

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


class AccountForm(forms.ModelForm):
    new_password = forms.CharField(
        label=_('New password'), required=False, widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        help_text=_("Leave blank if you don't want to change it."),
    )
    confirm_password = forms.CharField(
        label=_('Confirm the new password'), required=False, widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )
    current_password = forms.CharField(
        label=_('Current password'), widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
        help_text=_('Needed to confirm your changes.'),
    )

    class Meta:
        model = User
        fields = ['email']

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean_current_password(self):
        password = self.cleaned_data['current_password']
        if not self.instance.check_password(password):
            raise forms.ValidationError(_('That is not your current password.'))
        return password

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get('new_password')
        if password != cleaned.get('confirm_password'):
            self.add_error('confirm_password', _("The two passwords don't match."))
        elif password:
            try:
                validate_password(password, self.instance)
            except forms.ValidationError as error:
                self.add_error('new_password', error)
        return cleaned

    def save(self, commit=True):
        if self.cleaned_data['new_password']:
            self.instance.set_password(self.cleaned_data['new_password'])
        return super().save(commit)
