import hashlib
import secrets

from datetime import timedelta

from django.conf import settings
from accounts.models import PendingRegistration

from django.db import transaction
from django.utils import timezone

from notifications.telegram import request_contact, send_message
from notifications.models import TelegramLinkToken

def normalize_phone_number(phone):
    import re

    phone = re.sub(r'\D', '', str(phone))

    if phone.startswith('00218'):
        phone = phone[2:]

    elif phone.startswith('0'):
        phone = '218' + phone[1:]

    elif not phone.startswith('218'):
        phone = '218' + phone

    return phone
    
def process_registration_link(token, telegram_user, chat_id):

    token_hash = hashlib.sha256(token.encode()).hexdigest()

    with transaction.atomic():

        link_token = TelegramLinkToken.objects.select_for_update().filter(
            token_hash=token_hash,
            purpose=TelegramLinkToken.Purpose.REGISTRATION,
            used_at__isnull=True,
            expires_at__gt=timezone.now()
        ).first()

        if not link_token:
            return False, 'لم يتم العثور على رابط التسجيل في قاعدة البيانات.'
        
        if link_token.used_at:
            return False, 'رابط التسجيل مستخدم مسبقاً.'
        
        if link_token.expires_at <= timezone.now():
            return False, 'انتهت صلاحية رابط التسجيل.'

        registration = PendingRegistration.objects.select_for_update().filter(
            id=link_token.registration_id,
            completed_at__isnull=True,
            expires_at__gt=timezone.now()
        ).first()

        if not registration:
            return False, 'عملية التسجيل غير موجودة أو انتهت صلاحيتها.'

        telegram_user_id = telegram_user['id']

        if (
            registration.telegram_user_id
            and registration.telegram_user_id != telegram_user_id
        ):
            return False, 'عملية التسجيل مرتبطة بحساب Telegram آخر.'

        # منع استخدام حساب Telegram نفسه لعمليتي تسجيل نشطتين.
        another_registration = PendingRegistration.objects.filter(
            telegram_user_id=telegram_user_id,
            completed_at__isnull=True,
            expires_at__gt=timezone.now()
        ).exclude(id=registration.id).exists()

        if another_registration:
            return False, 'حساب Telegram مرتبط بعملية تسجيل أخرى.'

        registration.telegram_user_id = telegram_user_id
        registration.chat_id = chat_id
        registration.save(update_fields=[
            'telegram_user_id',
            'chat_id'
        ])

        link_token.used_at = timezone.now()
        link_token.save(update_fields=['used_at'])

    request_contact(chat_id)

    return True, None
    
def process_contact(message):

    contact = message.get('contact')

    if not contact:
        return False

    telegram_user = message.get('from', {})

    # يجب أن تكون جهة الاتصال تخص مرسل الرسالة نفسه.
    if contact.get('user_id') != telegram_user.get('id'):
        send_message(
            message['chat']['id'],
            'يجب مشاركة رقم هاتفك الشخصي باستخدام الزر الموجود في الرسالة.'
        )
        return False

    telegram_user_id = telegram_user['id']
    chat_id = message['chat']['id']

    with transaction.atomic():

        registration = PendingRegistration.objects.select_for_update().filter(
            telegram_user_id=telegram_user_id,
            chat_id=chat_id,
            verified_at__isnull=True,
            completed_at__isnull=True,
            expires_at__gt=timezone.now()
        ).order_by('-created_at').first()

        if not registration:
            return False

        registered_phone = normalize_phone_number(
            registration.data.get('phone_number1', '')
        )

        telegram_phone = normalize_phone_number(
            contact.get('phone_number', '')
        )

        if registered_phone != telegram_phone:

            send_message(
                chat_id,
                'رقم الهاتف الذي شاركته لا يطابق الرقم الذي أدخلته أثناء التسجيل. '
                'يرجى العودة إلى Simplex ومراجعة رقم الهاتف.'
            )

            return False

        registration.verified_at = timezone.now()

        registration.save(update_fields=['verified_at'])

    send_message(
        chat_id,
        'تم التحقق من رقم هاتفك بنجاح! يمكنك العودة إلى Simplex لإكمال التسجيل.'
    )

    return True
    
def process_telegram_message(update):

    message = update.get('message')

    if not message:
        return

    text = message.get('text', '').strip()

    # استقبال رابط التسجيل.
    if text.startswith('/start'):

        parts = text.split(maxsplit=1)

        if len(parts) < 2:
            send_message(
                message['chat']['id'],
                'مرحباً بك في Simplex.'
            )
            return

        token = parts[1]

        success, error_message = process_registration_link(
            token=token,
            telegram_user=message['from'],
            chat_id=message['chat']['id']
        )

        if not success:
            send_message(
                message['chat']['id'],
                error_message
            )

        return

    # استقبال رقم الهاتف.
    if message.get('contact'):
        process_contact(message)

# ==============================================================


def create_telegram_link_token(purpose, user=None, registration=None):
    """إنشاء رابط مؤقت لربط محادثة Telegram."""

    if bool(user) == bool(registration):
        raise ValueError('حدد user أو registration فقط.')

    if purpose == TelegramLinkToken.Purpose.REGISTRATION:
        if not registration:
            raise ValueError('Registration is required.')

    elif purpose == TelegramLinkToken.Purpose.ACCOUNT_LINK:
        if not user:
            raise ValueError('User is required.')

    else:
        raise ValueError('Invalid token purpose.')

    raw_token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        raw_token.encode()
    ).hexdigest()

    TelegramLinkToken.objects.create(
        token_hash=token_hash,
        purpose=purpose,
        user=user,
        registration_id=registration.id if registration else None,
        expires_at=timezone.now() + timedelta(minutes=10)
    )

    bot_username = settings.TELEGRAM_BOT_USERNAME.lstrip('@')

    return f'https://t.me/{bot_username}?start={raw_token}'

