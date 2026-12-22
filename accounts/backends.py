from django.contrib.auth.backends import ModelBackend


class ApprovedUserBackend(ModelBackend):
    """Django calls this at login and on every request, so losing access takes effect at once."""

    def user_can_authenticate(self, user):
        return user.can_log_in
