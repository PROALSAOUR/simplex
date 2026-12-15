from datetime import timedelta

from django.contrib.auth.hashers import make_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.contrib.auth import get_user_model
from notifications.models import TelegramAccount

from accounts.models import (
    Store,
    UserProfile,
    PendingRegistration,
)

User = get_user_model()


def create_pending_registration(cleaned_data):
    """إنشاء عملية تسجيل مؤقتة دون إنشاء حساب المستخدم."""

    data = {
        'phone_number': cleaned_data['phone_number'],
        'store_name': cleaned_data['store_name'],
    }

    return PendingRegistration.objects.create(
        data=data,
        password_hash=make_password(cleaned_data['password']),
        expires_at=timezone.now() + timedelta(minutes=15)
    )

@transaction.atomic
def complete_registration(registration_id):
    """إنشاء حساب البائع بعد نجاح التحقق."""

    try:
        registration = PendingRegistration.objects.select_for_update().get(
            id=registration_id
        )
    except PendingRegistration.DoesNotExist:
        raise ValidationError('عملية التسجيل غير موجودة.')

    if registration.completed_at:
        raise ValidationError('تم إكمال عملية التسجيل مسبقاً.')

    if registration.expires_at <= timezone.now():
        raise ValidationError('انتهت صلاحية عملية التسجيل.')

    if not registration.verified_at:
        raise ValidationError('يجب التحقق من الحساب أولاً.')

    # التأكد من عدم استخدام البيانات مرة أخرى
    phone_number = registration.data['phone_number']
     # التأكد من عدم استخدام رقم الهاتف مسبقاً
    if UserProfile.objects.filter(phone_number=phone_number).exists():
        raise ValidationError('رقم الهاتف مستخدم بالفعل.')

    # إنشاء المستخدم
    # نستخدم رقم الهاتف كـ username داخلياً لتوافق Django User
    user = User(
        username=phone_number,
        password=registration.password_hash
    )
    user.save()

    # إنشاء ملف المستخدم
    UserProfile.objects.create(
        user=user,
        user_type='vendor',
        phone_number=phone_number
    )

    # إنشاء المتجر
    Store.objects.create(
        owner=user,
        name=registration.data['store_name'],
    )
    
    TelegramAccount.objects.create(
        user=user,
        telegram_user_id=registration.telegram_user_id,
        chat_id=registration.chat_id
    )

    # إنهاء عملية التسجيل
    registration.completed_at = timezone.now()
    registration.save(update_fields=['completed_at'])

    return user