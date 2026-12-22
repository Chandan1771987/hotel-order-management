from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect
from django.utils.translation import gettext as _


def admin_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_admin:
            messages.error(request, _('Only admins can open that page.'))
            return redirect('home')
        return view(request, *args, **kwargs)

    return wrapped
