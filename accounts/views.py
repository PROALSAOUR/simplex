from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth import authenticate, login, logout
from django.http import Http404, JsonResponse
from django.core.exceptions import ValidationError
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib.auth import update_session_auth_hash 
from django.db import transaction
from django.utils import timezone
from django.contrib import messages
from notifications.services import create_telegram_link_token
from notifications.models import TelegramLinkToken

from accounts.models import PendingRegistration 
from accounts.services import create_pending_registration , complete_registration
from accounts.forms import *
from accounts.validators import validate_username, get_redirect_url_for_user,  get_user_type 
from accounts.verification import *


@login_required(login_url='accounts:log_in') 
def account_details(request):
    """
    الدالة المسؤولة عن عرض الصفحة التي  تحتوي على بيانات الحساب الخاص بالبائع 
    يمكن فقط للبائعين الدخول اليها 
    """
    account_form = AccountUpdateForm(user=request.user)
    password_form = PasswordChangeForm(user=request.user)
    
    context = {
        'account_form': account_form,
        'password_form': password_form,
    }
    return render(request, 'accounts/account_details.html', context)

@login_required(login_url='accounts:log_in')
@require_POST
def edit_account_details(request):
    # التحقق من بيانات الحساب قبل حفظها.
    user = request.user
    form = AccountUpdateForm(request.POST, user=user)

    if not form.is_valid():
        return JsonResponse({
            'status': 'error',
            'message': 'يرجى تصحيح الأخطاء المدخلة.',
            'errors': form.errors.get_json_data(),
        })

    with transaction.atomic():
        # تحديث بيانات الحساب.
        user.username = form.cleaned_data['username']
        user.userprofile.name = form.cleaned_data['name']

        user.save()
        user.userprofile.save()

    return JsonResponse({
        'status': 'success',
        'message': 'تم تعديل بيانات الحساب بنجاح.',
        'name': user.userprofile.name,
        'username': user.username,
    })

@login_required(login_url='accounts:log_in')
def store_details(request, sid):
    # عرض بيانات المتجر أو حفظ جميع تعديلاته من نموذج واحد
    store = get_object_or_404(Store, id=sid)

    user_type = get_user_type(request.user)

    # منع البائع من الوصول إلى متجر ليس تابعًا له
    if user_type == 'vendor' and store.owner != request.user:
        raise Http404("المتجر غير موجود")

    if request.method == "POST":

        if user_type == "admin":
            form = StoreAdminUpdateForm(
                request.POST,
                request.FILES,
                instance=store
            )
        else:
            form = StoreUpdateForm(
                request.POST,
                request.FILES,
                instance=store
            )

        if form.is_valid():
            form.save()

            return JsonResponse({
                "status": "success",
                "message": "تم حفظ تعديلات المتجر بنجاح",

                "name": store.name,
                "location":store.location.name if store.location else "",
                "store_status": store.get_status_display(),
                "check_orders": store.get_check_orders_display(),

                "facebook": store.facebook,
                "instagram": store.instagram,
                "tiktok": store.tiktok,

                "phone_number1": store.phone_number1,
                "telegram": store.telegram,

                "logo_url": store.logo.url if store.logo else "",
            })

        errors = {
            field: [str(error) for error in error_list]
            for field, error_list in form.errors.items()
        }

        return JsonResponse({
            "status": "error",
            "errors": errors
        })

    # GET
    if user_type == "admin":
        form = StoreAdminUpdateForm(instance=store)
    else:
        form = StoreUpdateForm(instance=store)

    context = {
        "store": store,
        "form": form,
        "USER_TYPE": user_type,
    }

    return render(
        request,
        "accounts/store_details.html",
        context
    )

def check_username(request):
    """دالة التحقق من اليوزرنيم بشكل مباشر عند انشاء حساب"""
    
    username = request.GET.get('username')
    current_user_id = request.GET.get('current_user_id')        
    try:
        current_user_id = int(current_user_id)
    except (TypeError, ValueError):
        current_user_id = None

    try:
        validate_username(username, current_user_id)
    except ValidationError as e:
        return JsonResponse({
            "status": "error",
            "message": " ".join(e.messages)
        })

    return JsonResponse({
        "status": "success",
        "message": "متاح"
    })

def check_phone_number(request):
    """
    دالة التحقق من رقم الهاتف بشكل مباشر
    يتم استدعائها من خلال جافاسكربت عند انشاء حساب جديد اوانشاء طلب سواء كان طلب يدوي او من خلال زبون
    """
    
    phone_number = request.GET.get('phone_number')

    try:
        validate_phone_number(phone_number)
        
    except Exception as e:
        return JsonResponse({
            "status": "error",
            "message": " ".join(e.messages)
        })

    return JsonResponse({
        "status": "success",
        "message": "رقم الهاتف صالح"
    })

def log_in(request): 
    """الدالة المسؤولة عن صفحة تسجيل الدخول لكل من الادارة و اللبائعين"""

    # لو المستخدم مسجل دخوله بالفعل جيب الرابط المناسب وقم بتحويله اليه
    if request.user.is_authenticated:
        redirect_url = get_redirect_url_for_user(request.user)
        return redirect(redirect_url or 'landing_page')
    
    form = LoginForm(request.POST or None)
    
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data.get('username'),
            password= form.cleaned_data.get('password')
            )
        if user:                
            redirect_url = get_redirect_url_for_user(user)            
            login(request, user)
            return redirect(redirect_url or 'landing_page')
            
        form.add_error(None, "اسم المستخدم أو كلمة المرور غير صحيحة")
            
    context = {
        'form': form,
    }
    return render(request, 'accounts/log_in.html', context)

def log_out(request):
    '''
    الدالة المسؤولة عن آلية تسجيل الخروج 
    لايوجد صفحة لها تعمل عند استدعائها من الصفحة الخاصة بالحساب  
    بعد تأكيد تسجيل الخروج يتم تسجيل خروج المستخدم وتحويله لصفحة اللاند
    '''
    if request.user.is_authenticated: 
        logout(request)
        return redirect('landing_page')
    else:
        return JsonResponse({
            "status": "error",
            "message": "المستخدم لم يقم بتسجيل الدخول بعد"
        })

# =========================
# دوال انشاء حساب جديد والتحقق من رقم الهاتف من خلال Telegram

def sign_up(request):
    """الدالة المسؤولة عن صفحة انشاء حساب جديد للبائعين"""

    # لو المستخدم مسجل دخوله بالفعل جيب الرابط المناسب وقم بتحويله اليه
    if request.user.is_authenticated:
        redirect_url = get_redirect_url_for_user(request.user)
        return redirect(redirect_url or 'landing_page')
        
    if request.method == 'POST':
        form = StoreRegisterForm(request.POST)
        if form.is_valid():
            registration = create_pending_registration(
                form.cleaned_data
            )
            telegram_link = create_telegram_link_token(
                purpose=TelegramLinkToken.Purpose.REGISTRATION,
                registration=registration
            )

            request.session['pending_registration_id'] = str(registration.id)
            request.session['telegram_link'] = telegram_link

            return redirect(
                'accounts:verify_registration',
                registration_id=registration.id
            )

    else:
        form = StoreRegisterForm()
        
    context = {
        'form': form,
    }
    return render(request, 'accounts/sign_up.html', context)

def verify_registration(request, registration_id):

    registration = get_object_or_404(
        PendingRegistration,
        id=registration_id,
        completed_at__isnull=True
    )

    # التأكد من أن عملية التسجيل تخص الجلسة الحالية
    if request.session.get('pending_registration_id') != str(registration.id):
        return redirect('accounts:sign_up')

    # التأكد من أن عملية التسجيل لم تنتهِ صلاحيتها
    if registration.expires_at <= timezone.now():
        request.session.pop('pending_registration_id', None)
        request.session.pop('telegram_link', None)

        messages.error(request, 'انتهت صلاحية عملية التسجيل. يرجى المحاولة مجدداً.')
        return redirect('accounts:sign_up')

    return render(
        request,
        'accounts/verify_registration.html',
        {
            'registration': registration,
            'telegram_link': request.session.get('telegram_link'),
        }
    )
    
@require_POST
def complete_pending_registration(request, registration_id):

    registration = get_object_or_404(
        PendingRegistration,
        id=registration_id
    )

    if request.session.get('pending_registration_id') != str(registration.id):
        return JsonResponse({
            'success': False,
            'message': 'عملية التسجيل غير صالحة.'
        }, status=403)

    # إذا أُنشئ الحساب سابقاً، لا ننشئه مرة أخرى
    if registration.completed_at:
        request.session['completed_registration_id'] = str(registration.id)

        return JsonResponse({
            'success': True,
            'completed': True
        })

    if registration.expires_at <= timezone.now():
        return JsonResponse({
            'success': False,
            'message': 'انتهت صلاحية عملية التسجيل.'
        }, status=400)

    if not registration.verified_at:
        return JsonResponse({
            'success': True,
            'verified': False
        })

    try:

        complete_registration(registration.id)

        request.session['completed_registration_id'] = str(registration.id)

        return JsonResponse({
            'success': True,
            'completed': True
        })

    except ValidationError as error:

        return JsonResponse({
            'success': False,
            'message': error.messages[0]
        }, status=400)

def finish_registration(request, registration_id):

    registration = get_object_or_404(
        PendingRegistration,
        id=registration_id,
        completed_at__isnull=False
    )

    if request.session.get('completed_registration_id') != str(registration.id):
        return redirect('accounts:sign_up')

    user = registration.user if hasattr(registration, 'user') else None

    if not user:
        from django.contrib.auth import get_user_model

        User = get_user_model()

        user = User.objects.filter(
            username=registration.data['username']
        ).first()

    if not user:
        messages.error(request, 'تعذر العثور على الحساب.')
        return redirect('accounts:sign_up')

    login(
        request,
        user,
        backend='django.contrib.auth.backends.ModelBackend'
    )

    request.session.pop('pending_registration_id', None)
    request.session.pop('completed_registration_id', None)
    request.session.pop('telegram_link', None)

    messages.success(request, 'مرحباً بك في Simplex!')

    return redirect('store:vendors_dashboard')

# دوال صفحات نسيان كلمة السر =========================

def forget_password(request):

    if request.method == 'POST':

        phone_number = request.POST.get('phone_number', '').strip()

        try:
            verification, status = request_password_reset(phone_number)
            if status == 'sent' and verification:

                request.session['password_reset_phone'] = normalize_phone_number(
                    phone_number
                )

                request.session['password_reset_code_id'] = str(
                    verification.id
                )

                request.session.pop('password_reset_verified', None)

                return redirect('accounts:verify_password_reset')

            if status == 'cooldown':
                messages.error(
                    request,
                    'يرجى الانتظار 60 ثانية قبل طلب رمز جديد.'
                )

            elif status == 'limit':
                messages.error(
                    request,
                    'لقد وصلت إلى الحد الأقصى لطلبات إرسال الرموز. حاول لاحقاً.'
                )

            else:
                messages.success(
                    request,
                    'يرجى اعادة التحقق من رقم الهاتف والمحاولة مرة اخرى'
                )

        except Exception:
            print('Password reset OTP sending failed')

            messages.error(
                request,
                'تعذر إرسال رمز التحقق حالياً. يرجى المحاولة لاحقاً.'
            )

    return render(request, 'accounts/forget_password.html')
def verify_password_reset(request):

    code_id = request.session.get('password_reset_code_id')

    if not code_id:
        messages.error(
            request,
            'انتهت عملية التحقق. يرجى طلب رمز جديد.'
        )
        return redirect('accounts:forget_password')

    if request.method == 'POST':

        entered_code = request.POST.get('code', '').strip()

        success, status = verify_password_reset_code(
            code_id,
            entered_code
        )

        if success:
            request.session['password_reset_verified'] = code_id

            return redirect('accounts:set_new_password')

        error_messages = {
            'invalid': 'رمز التحقق غير صالح.',
            'expired': 'انتهت صلاحية رمز التحقق. يرجى طلب رمز جديد.',
            'incorrect': 'رمز التحقق غير صحيح.',
            'attempts_exceeded': 'انتهت المحاولات المسموح بها. يرجى طلب رمز جديد.',
        }

        messages.error(
            request,
            error_messages.get(status, 'تعذر التحقق من الرمز.')
        )
    
    verification = VerificationCode.objects.filter(
        id=code_id,
        used_at__isnull=True
    ).first()

    remaining_attempts = (
        max(0, 5 - verification.attempts)
        if verification else 0
    )

    return render(
        request,
        'accounts/verify_password_reset.html',
         {
        'remaining_attempts': remaining_attempts
    }
    )
    
@require_POST
def resend_password_reset_code(request):

    phone_number = request.session.get('password_reset_phone')

    if not phone_number:
        return redirect('accounts:forget_password')

    try:
        verification, status = request_password_reset(phone_number)

        if verification:
            request.session['password_reset_code_id'] = str(verification.id)
            request.session.pop('password_reset_verified', None)

        if status == 'cooldown':
            messages.warning(
                request,
                'يرجى الانتظار 60 ثانية قبل طلب رمز جديد.'
            )

        elif status == 'limit':
            messages.warning(
                request,
                'لقد وصلت إلى الحد الأقصى لإرسال الرموز. حاول بعد 5 دقائق.'
            )

        else:
            messages.info(
                request,
                'إذا كان الحساب مؤهلاً للاستعادة، فسيتم إرسال رمز جديد.'
            )

    except Exception:
        messages.error(request, 'تعذر إرسال الرمز حالياً.')

    return redirect('accounts:verify_password_reset')

def set_new_password(request):
    #change-later إذا كان المستخدم مسجّل الدخول، يجب التأكد أيضاً من أن حساب Telegram ورقم الهاتف المستخدمين للاستعادة يعودان إلى حسابه نفسه، حتى لا يتمكن من تغيير كلمة مرور حساب آخر مع الاحتفاظ بجلسته الحالية.

    code_id = request.session.get('password_reset_code_id')

    verified_id = request.session.get('password_reset_verified')

    if not code_id or code_id != verified_id:
        return redirect('accounts:forget_password')

    if request.method == 'POST':

        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if new_password != confirm_password:
            messages.error(request, 'كلمتا المرور غير متطابقتين.')

        else:
            try:
                was_authenticated = request.user.is_authenticated
                
                complete_password_reset(
                    code_id,
                    new_password
                )
                
                # الحفاظ على جلسة المستخدم بعد تغيير كلمة المرور.
                if was_authenticated:
                    request.user.refresh_from_db()
                    update_session_auth_hash(request, request.user)

                # حذف بيانات عملية الاستعادة من الجلسة.
                request.session.pop('password_reset_phone', None)
                request.session.pop('password_reset_code_id', None)
                request.session.pop('password_reset_verified', None)

                messages.success(
                    request,
                    'تم تغيير كلمة المرور بنجاح.'
                )

                if was_authenticated:
                    return redirect('accounts:account_details')
                
                return redirect('accounts:log_in')
                
            except ValidationError as error:
                messages.error(request, error.messages[0])

    return render(
        request,
        'accounts/set_new_password.html'
    )
    
# ======================================================