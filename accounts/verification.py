import re
import secrets

from datetime import timedelta

from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.models import Store, VerificationCode
from notifications.telegram import send_message

def normalize_phone_number(phone):
    """توحيد صيغة رقم الهاتف الليبي."""

    phone = re.sub(r'\D', '', str(phone))

    if phone.startswith('00218'):
        phone = phone[2:]

    elif phone.startswith('0'):
        phone = '218' + phone[1:]

    elif not phone.startswith('218'):
        phone = '218' + phone

    return phone

def request_password_reset(phone_number):
    """
    إنشاء رمز OTP وإرساله إلى Telegram المرتبط بالمستخدم.

    الحد الأقصى:
    - 3 رموز خلال 5 دقيقة.
    - انتظار 60 ثانية بين الإرسالات.
    """

    now = timezone.now()

    normalized_phone = normalize_phone_number(phone_number)

    # إنشاء الصيغ المحتملة للرقم للبحث في قاعدة البيانات.
    local_phone = '0' + normalized_phone[3:]

    phone_variants = [
        normalized_phone,
        '+' + normalized_phone,
        '00' + normalized_phone,
        local_phone,
        f'{local_phone[:3]}-{local_phone[3:]}',
    ]

    store = Store.objects.filter(
        phone_number1__in=phone_variants,
        owner__userprofile__user_type='vendor'
    ).select_related('owner').first()

    if not store:
        return None, 'unavailable'

    user = store.owner

    # الحصول على حساب Telegram المرتبط بالمستخدم.
    try:
        telegram_account = user.telegram_account
    except Exception:
        return None, 'unavailable'

    if not telegram_account.is_active:
        return None, 'unavailable'

    # قفل المستخدم أثناء فحص حدود الإرسال.
    with transaction.atomic():

        # إعادة قراءة المستخدم مع قفله.
        from django.contrib.auth import get_user_model
        User = get_user_model()

        user = User.objects.select_for_update().get(pk=user.pk)

        recent_codes = VerificationCode.objects.filter(
            user=user,
            purpose=VerificationCode.Purpose.PASSWORD_RESET,
            created_at__gte=now - timedelta(minutes=5)
        )

        # عدد الرموز التي أُنشئت خلال آخر 5 دقائق.
        if recent_codes.count() >= 3:
            return None, 'limit'

        # آخر رمز تم إنشاؤه.
        latest_code = VerificationCode.objects.filter(
            user=user,
            purpose=VerificationCode.Purpose.PASSWORD_RESET
        ).order_by('-created_at').first()

        # منع إعادة الإرسال قبل مرور 60 ثانية.
        if latest_code:
            elapsed = (now - latest_code.created_at).total_seconds()

            if elapsed < 60:
                return None, 'cooldown'

        # إبطال الرموز السابقة غير المستخدمة.
        VerificationCode.objects.filter(
            user=user,
            purpose=VerificationCode.Purpose.PASSWORD_RESET,
            used_at__isnull=True
        ).update(used_at=now)

        # إنشاء رمز عشوائي مكون من 6 أرقام.
        code = f'{secrets.randbelow(1000000):06d}'

        verification = VerificationCode.objects.create(
            user=user,
            phone_number=normalized_phone,
            purpose=VerificationCode.Purpose.PASSWORD_RESET,
            code_hash=make_password(code),
            expires_at=now + timedelta(minutes=5)
        )

    # إرسال الرمز بعد انتهاء معاملة قاعدة البيانات.
    try:
        send_message(
            telegram_account.chat_id,
            (
                'Simplex\n\n'
                'طلب استعادة كلمة المرور.\n\n'
                f'رمز التحقق الخاص بك هو: {code}\n\n'
                'صلاحية الرمز: 5 دقائق.\n'
                'إذا لم تطلب استعادة كلمة المرور، يمكنك تجاهل هذه الرسالة.'
            )
        )

    except Exception:
        # إبطال الرمز إذا فشل الإرسال.
        VerificationCode.objects.filter(
            pk=verification.pk,
            used_at__isnull=True
        ).update(used_at=timezone.now())

        raise

    return verification, 'sent'

def verify_password_reset_code(verification_id, entered_code):
    """التحقق من رمز استعادة كلمة المرور."""

    with transaction.atomic():

        verification = VerificationCode.objects.select_for_update().filter(
            id=verification_id,
            purpose=VerificationCode.Purpose.PASSWORD_RESET,
            used_at__isnull=True
        ).first()

        if not verification:
            return False, 'invalid'

        if verification.is_verified:
            return True, 'verified'

        if verification.expires_at <= timezone.now():
            return False, 'expired'

        if verification.attempts >= 5:
            return False, 'attempts_exceeded'

        if not check_password(entered_code, verification.code_hash):

            verification.attempts += 1

            if verification.attempts >= 5:
                verification.used_at = timezone.now()

            verification.save(
                update_fields=['attempts', 'used_at']
            )

            return False, 'incorrect'

        verification.is_verified = True

        verification.save(update_fields=['is_verified'])

        return True, 'verified'
    
def complete_password_reset(verification_id, new_password):
    """تغيير كلمة المرور بعد نجاح التحقق من OTP."""

    with transaction.atomic():

        verification = VerificationCode.objects.select_for_update().filter(
            id=verification_id,
            purpose=VerificationCode.Purpose.PASSWORD_RESET,
            is_verified=True,
            used_at__isnull=True
        ).select_related('user').first()

        if not verification:
            raise ValidationError('عملية استعادة كلمة المرور غير صالحة.')

        if verification.expires_at <= timezone.now():
            raise ValidationError('انتهت صلاحية رمز التحقق.')

        user = verification.user

        # التحقق من قوة كلمة المرور وفق إعدادات Django.
        #change-later تحقق من كلمة السر وفقا لشروطك الخاصة
        validate_password(new_password, user)

        # تعيين كلمة المرور الجديدة.
        user.set_password(new_password)
        user.save(update_fields=['password'])

        # اعتبار رمز التحقق مستخدماً.
        now = timezone.now()

        verification.used_at = now
        verification.save(update_fields=['used_at'])

        # إبطال أي رموز استعادة أخرى غير مستخدمة.
        VerificationCode.objects.filter(
            user=user,
            purpose=VerificationCode.Purpose.PASSWORD_RESET,
            used_at__isnull=True
        ).update(used_at=now)

    return True
