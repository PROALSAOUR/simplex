# ملف مخصص لدوال التحقق من البيانات في النماذج مثل التحقق من صحة رقم الهاتف او اليوزر نيم او اي تحقق اخر ممكن نحتاجه في المستقبل
import phonenumbers, re
from django.core.exceptions import ValidationError


def validate_phone_number(phone_number):
    """هذه الدالة تتحقق من صحة رقم الهاتف بحيث يكون رقم ليبي صالح ويتم تحويله لصيغة دولية موحدة"""

    # ازالة أي مسافات زائدة من الرقم قبل بدء التحقق 
    phone_number = (phone_number or "").strip()
    
    # التحقق اولا من صحة الرقم قبل محاولة تحويله
    if phone_number is None:
        raise ValidationError("يرجى إدخال رقم هاتف.")
    elif not phone_number.startswith('09') and not phone_number.startswith('+218'):
        raise ValidationError("رقم الهاتف يجب أن يبدأ بـ 09 أو +218")
    elif not re.fullmatch(r"[0-9+-]+", phone_number):
        raise ValidationError( "رقم الهاتف يجب أن يحتوي على أرقام فقط، ويمكن أن يتضمن + أو -")
    elif len(phone_number) < 10:
        raise ValidationError("رقم الهاتف قصير جداً")
    elif len(phone_number) > 15:
        raise ValidationError("رقم الهاتف طويل جداً")

    try:
        parsed_phone = phonenumbers.parse(phone_number, "LY")

    except phonenumbers.NumberParseException:
        raise ValidationError("يرجى إدخال رقم هاتف صحيح.")

    # التحقق من كونه رقمًا صالحًا فعلاً
    if not phonenumbers.is_valid_number(parsed_phone):
        raise ValidationError("رقم الهاتف غير صالح.")

    # إرجاع الرقم بصيغة محلية موحدة
    return phonenumbers.format_number(
        parsed_phone,
        phonenumbers.PhoneNumberFormat.NATIONAL
    )

def get_redirect_url_for_user(user):
    """
    دالة تستقبل كائن مستخدم وتتحقق من نوعه وتعيد رابط التوجيه المناسب وفقا لذلك
    """
    
    try:
        user_profile = user.userprofile
    except:
        return None

    if user_profile.user_type == 'vendor':
        store = user.stores.first()
        if not store:
            return None
        return 'store:vendors_dashboard'

    elif user_profile.user_type == 'admin':
        return 'admins:dashboard'

    return None
        
def get_user_type(user):
    """دالة تستقبل كائن مستخدم وتتحقق من نوعه وتعيد نوعه"""
    try:
        return user.userprofile.user_type
    except:
        return None