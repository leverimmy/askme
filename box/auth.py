from django.conf import settings
from django.contrib.auth.backends import ModelBackend


class OwnerBackend(ModelBackend):
    """Enforce the same owner check on login and when loading an existing session."""

    def user_can_authenticate(self, user):
        return (
            super().user_can_authenticate(user)
            and user.is_superuser
            and user.username == settings.OWNER_USERNAME
        )
