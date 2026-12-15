from django.conf import settings
from django.db import models


class TelegramAccount(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='telegram_account'
    )

    telegram_user_id = models.BigIntegerField(unique=True)

    chat_id = models.BigIntegerField(unique=True)

    username = models.CharField(
        max_length=100,
        blank=True
    )

    first_name = models.CharField(
        max_length=100,
        blank=True
    )

    is_active = models.BooleanField(default=True)

    linked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Telegram - {self.user}'
    
class TelegramLinkToken(models.Model):

    class Purpose(models.TextChoices):
        ACCOUNT_LINK = 'account_link', 'Account Link'
        REGISTRATION = 'registration', 'Registration'

    token_hash = models.CharField(
        max_length=64,
        unique=True
    )

    purpose = models.CharField(
        max_length=20,
        choices=Purpose.choices
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    registration_id = models.UUIDField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    expires_at = models.DateTimeField()

    used_at = models.DateTimeField(
        null=True,
        blank=True
    )
    
class TelegramUpdate(models.Model):

    update_id = models.BigIntegerField(unique=True)

    processed_at = models.DateTimeField(auto_now_add=True)

    