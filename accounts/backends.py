from django.contrib.auth.backends import BaseBackend
from django.contrib.auth import get_user_model
from .models import UserProfile


User = get_user_model()

# Custom authentication backend to authenticate users using their phone number and password

class PhoneNumberBackend(BaseBackend):

    def authenticate(self, request, phone_number=None, password=None, **kwargs):

        if not phone_number or not password:
            return None

        try:
            profile = UserProfile.objects.select_related('user').get(
                phone_number=phone_number
            )
        except UserProfile.DoesNotExist:
            return None

        user = profile.user

        if user.check_password(password) and user.is_active:
            return user

        return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None