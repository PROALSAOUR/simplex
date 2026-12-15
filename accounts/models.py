from django.db import models
from django.contrib.auth.models import User
from admins.models import City
import uuid
from django.conf import settings


"""
======== بالنسبة للبائع ========
تسجيل الدخول يتم من خلال اليوزرنيم والباسورد الخاصين بالبائع حيث يتم جلب المتجر المرتبط بهم والدخول اليه
انشاء حساب بنموذج واحد يوجد به حقول البائع والمتجر معا لتسهيل عملية التسجيل وربط البائع بالمتجر مباشرة عند انشاء الحساب
يمكن للبائع اضافة وتعديل جميع بيانات المتجر بإستثناء الحالة  ورقم الهاتف حيث انه ان اراد تغيررهم عليه التواصل مع الادارة لكي يغيروها له
======== اما بالنسبة للإدارة ========
تسجيل الدخول يتم من خلال اليوزرنيم والباسورد الخاصين بالإدارة حيث يتم تسجيل الدخول من نفس الصفحة التي يسجل بها الباعة دخولهم ولكن يتم تمييزهم من خلال نوع المستخدم في ملف البروفايل الخاص بهم
يمكن للاداري ذو صلاحية السوبريوزر  انشاء حسابات اداريين اخرين بنفس صلاحياته او بصلاحيات اقل حسب رغبته
انشاء حساب اداري يتم من خلال لوحة التحكم فقط ولا يوجد نموذج او صفحة انشاء خاصة بهم
يمكن للاداري تعديل المتاجر ولكن لايمكنه حذفها كما لايمكنه تعديل حسابات الباعة لان هذه الصلاحيات خاصة بالمالك فقط
======== هيكلية نظام المستخدمين في المشروع ======== 

"""

class UserProfile(models.Model):
    USER_TYPES = [
        ('admin', 'إدارة'),
        ('vendor', 'بائع'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    user_type = models.CharField(max_length=10, choices=USER_TYPES)
    
    name = models.CharField(
        max_length=20,
        verbose_name='الاسم الثنائي',
        help_text='أدخل الاسم الأول والاسم الأخير',
    )

    def __str__(self):
        return self.name
    
    @property
    def store(self):
        """
        يعيد المتجر المرتبط بالمستخدم الحالي.
        حالياً يتم إرجاع أول متجر فقط (لأن كل مستخدم يملك متجر واحد).
        سيتم تطويره لاحقاً لدعم اختيار المتجر النشط (Active Store).
        """
        return self.user.stores.first()
    
    class Meta:
        verbose_name = 'ملف شخصي'
        verbose_name_plural = 'الملفات الشخصية'

class Store(models.Model):    
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='stores',
        verbose_name='مالك المتجر',
    )
    name = models.CharField(max_length=30 , verbose_name="اسم المتجر", help_text="قم بإدخال اسم المتجر")
    
    STATUS_CHOICES = [
        ('pending', 'جاري المراجعة'), 
        ('active', 'مُفعل'), 
        ('inactive', 'غير مُفعل')
    ]

    
    status = models.CharField(verbose_name='حالة المتجر', max_length=20, choices=STATUS_CHOICES, default='pending')
    logo = models.ImageField(upload_to='vendors/Stores/logos' , verbose_name="صورة لوجو المتجر", default='default/default_store_logo.png') 
    location = models.ForeignKey(City, on_delete=models.PROTECT, null=True, blank=True, verbose_name="الموقع", help_text="قم بإدخال موقع المتجر الخاص بك ")
    check_orders = models.BooleanField(default=True, choices=[(False, 'غير مُفعل'), (True, 'مُفعل'),], verbose_name="تحقق من الطلبات " , help_text="في حال التفعيل سيقوم احد الموظفين لدينا من الاتصال بالزبون والتأكد من الطلب قبل ارسال اشعار اليك مما يقلل من الطلبات الوهمية")
    # جميع حقول السوشيال ميديا يتم اضافتها بعد انشاء الحساب وتفعيله الا رقم الهاتف يجب ادخاله اثناء انشاء الحساب لانه يستخدم في التواصل مع الادارة لتفعيل الحساب
    phone_number1 = models.CharField(verbose_name='رقم الهاتف',  max_length=15, help_text='قم بإدخال رقم الهاتف الخاص بمتجرك (ملاحظة : يجب ان يكون الرقم مربوطاً بواتساب لأننا سوف نقوم بالتواصل معك على واتساب لتفعيل حسابك) ')# يجب ان يقوم بإدخاله لان الادارة سوف تتواصل معه على هذا الرقم لتفعيل حسابه
    telegram = models.CharField(verbose_name='معرف التليجرام', blank=True, max_length=20, help_text="قم بإدخال رقم التليجرام الخاص بالمتجر حيث سوف يتم ارسال التنبيهات الخاصة بمتجرك من خلاله")
    facebook = models.URLField(verbose_name='فيسبوك', blank=True, help_text='قم بإدخال رابط بروفايل صفحة الفيسبوك الخاصة بمتجرك')
    instagram = models.URLField(verbose_name='انستاجرام', blank=True, help_text='قم بإدخال رابط بروفايل صفحة الانستاجرام الخاصة بمتجرك')
    tiktok = models.URLField(verbose_name='تيكتوك', blank=True, help_text='قم بإدخال رابط صفحة تيكتوك الخاصة بمتجرك')
    created_at = models.DateTimeField(auto_now_add=True , verbose_name='تاريخ الإنشاء')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='تاريخ آخر تحديث')
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'متجر'
        verbose_name_plural = 'المتاجر'

class PendingRegistration(models.Model):
    """
    لماذا نحتاج هذا النموذج؟
    لأن المستخدم في مرحلة التسجيل لا يملك حساب User بعد، وبالتالي لا يمكن ربطه مباشرة بنموذج TelegramAccount.
    سنحفظ بياناته مؤقتاً هنا، وبعد نجاح التحقق ننشئ الحساب الفعلي.
    """
    

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # بيانات التسجيل التي اجتازت التحقق من النموذج
    data = models.JSONField()

    # كلمة المرور محفوظة بصيغة Django المشفرة، وليس كنص عادي
    password_hash = models.CharField(max_length=128)

    # بيانات حساب Telegram الذي بدأ عملية التسجيل
    telegram_user_id = models.BigIntegerField(
        null=True,
        blank=True
    )

    chat_id = models.BigIntegerField(
        null=True,
        blank=True
    )

    expires_at = models.DateTimeField()

    verified_at = models.DateTimeField(
        null=True,
        blank=True
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Pending Registration - {self.id}'

class VerificationCode(models.Model):

    class Purpose(models.TextChoices):
        
        PASSWORD_RESET = 'password_reset', 'استعادة كلمة المرور'
        PASSWORD_CHANGE = 'password_change', 'تغيير كلمة المرور'
        #add-later  حاليا لا يوجد خيار لتغيير رقم الهاتف من قبل المستخدم ولكن يمكن للادارة تغييره له سيتم اضافة هذا الخيار لاحقاً في حال اردنا ان نسمح للمستخدم بتغيير رقم الهاتف بنفسه
        PHONE_CHANGE = 'phone_change', 'تغيير رقم الهاتف' 

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='verification_codes'
    )

    phone_number = models.CharField(max_length=20)

    purpose = models.CharField(
        max_length=30,
        choices=Purpose.choices
    )

    code_hash = models.CharField(max_length=128)

    attempts = models.PositiveSmallIntegerField(default=0)

    is_verified = models.BooleanField(default=False)

    expires_at = models.DateTimeField()

    created_at = models.DateTimeField(auto_now_add=True)

    used_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = 'رمز تحقق'
        verbose_name_plural = 'رموز التحقق'
        indexes = [
            models.Index(
                fields=['user', 'purpose', '-created_at']
            )
        ]

    def __str__(self):
        return f'{self.user} - {self.purpose}'