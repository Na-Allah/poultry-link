from django.contrib.auth.backends import ModelBackend

from apps.accounts.models import User


class IdentifierBackend(ModelBackend):
    def authenticate(self, request, identifier=None, password=None, **kwargs):
        if not identifier:
            return None
        identifier = identifier.strip()
        lookup = (
            {"email": identifier.lower()}
            if "@" in identifier
            else {"phone": identifier}
        )
        try:
            user = User.objects.get(**lookup)
        except User.DoesNotExist:
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
