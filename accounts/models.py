from django.db import models
from django.contrib.auth.base_user import AbstractBaseUser
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
from django.db.models import Q, F
from .managers import UserManager

# مفسر صيغة الـ MAC Address للتأكد من الصيغة القياسية (XX:XX:XX:XX:XX:XX)
mac_validator = RegexValidator(
    regex=r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$",
    message="صيغة عنوان الـ MAC غير صالحة. يجب أن تكون مثل: AA:BB:CC:DD:EE:FF"
)


class Tier(models.Model):
    """1. فئات ومستويات الولاء (Tiers)"""
    name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="اسم الفئة"
    )
    min_cards_required = models.PositiveIntegerField(
        default=0,
        unique=True,
        verbose_name="الحد الأدنى لعدد الكروت"
    )
    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0.00), MaxValueValidator(100.00)],
        verbose_name="نسبة الخصم %"
    )
    transfer_fee_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0.00), MaxValueValidator(100.00)],
        verbose_name="نسبة رسوم التحويل %"
    )
    badge_icon = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="أيقونة الشارة"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط"
    )

    class Meta:
        db_table = "tiers"
        verbose_name = "فئة الولاء"
        verbose_name_plural = "فئات الولاء (Tiers)"
        ordering = ["min_cards_required"]
        constraints = [
            models.CheckConstraint(
                condition=Q(min_cards_required__gte=0),
                name="chk_tiers_min_cards"
            ),
            models.CheckConstraint(
                condition=Q(discount_percent__range=(0, 100)),
                name="chk_tiers_discount"
            ),
            models.CheckConstraint(
                condition=Q(transfer_fee_percent__range=(0, 100)),
                name="chk_tiers_transfer_fee"
            ),
        ]

    def __str__(self):
        return f"{self.name} (خصم: {self.discount_percent}%)"


class User(AbstractBaseUser):
    """2. المستخدمين المخصصين للنظام (Users)"""
    
    class Role(models.TextChoices):
        ADMIN = "admin", "مدير النظام"
        USER = "user", "مستخدم عادي"

    class Status(models.TextChoices):
        ACTIVE = "active", "نشط"
        INACTIVE = "inactive", "معطل"
        PENDING = "pending", "قيد الانتظار"
        BANNED = "banned", "محظور"

    id = models.BigAutoField(primary_key=True)
    username = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        verbose_name="اسم المستخدم"
    )
    email = models.EmailField(
        max_length=255,
        unique=True,
        db_index=True,
        verbose_name="البريد الإلكتروني"
    )
    email_verified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ تأكيد البريد"
    )
    # ربط حقل كلمة المرور بالحقل المقابل في الـ SQL
    password = models.CharField(
        max_length=255,
        db_column="password_hash",
        verbose_name="كلمة المرور المشفرة"
    )
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.USER,
        verbose_name="الدور والصلاحية"
    )
    referral_code = models.CharField(
        max_length=15,
        unique=True,
        db_index=True,
        verbose_name="كود الإحالة الخاص"
    )
    referred_by = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="referrals_made",
        db_column="referred_by_id",
        verbose_name="المُحيل (تمت الدعوة عبر)"
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name="حالة الحساب"
    )
    last_login = models.DateTimeField(
        null=True,
        blank=True,
        db_column="last_login_at",
        verbose_name="آخر تسجيل دخول"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاريخ التحديث"
    )

    objects = UserManager()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    class Meta:
        db_table = "users"
        verbose_name = "مستخدم"
        verbose_name_plural = "المستخدمين (Users)"
        constraints = [
            models.CheckConstraint(
                condition=~Q(referred_by=models.F("id")),
                name="chk_users_no_self_referral"
            ),
        ]

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    def clean(self):
        super().clean()
        if self.username:
            self.username = self.username.strip().lower()
        if self.email:
            self.email = self.email.strip().lower()
        if self.referral_code:
            self.referral_code = self.referral_code.strip().upper()

    # دوال التوافقية مع Django Admin دون حاجة لجداول PermissionsMixin المعقدة
    @property
    def is_staff(self):
        return self.role == self.Role.ADMIN

    @property
    def is_superuser(self):
        return self.role == self.Role.ADMIN

    @property
    def is_active(self):
        return self.status == self.Status.ACTIVE

    def has_perm(self, perm, obj=None):
        return self.is_staff

    def has_module_perms(self, app_label):
        return self.is_staff


class UserProfile(models.Model):
    """3. الملف الشخصي للمستخدم ورصيد النقاط (User Profiles)"""
    id = models.BigAutoField(primary_key=True)
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
        db_column="user_id",
        verbose_name="المستخدم"
    )
    tier = models.ForeignKey(
        Tier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="profiles",
        db_column="tier_id",
        verbose_name="فئة الولاء الحالية"
    )
    full_name = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="الاسم الكامل"
    )
    phone = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name="رقم الهاتف"
    )
    points_balance = models.IntegerField(
        default=0,
        verbose_name="رصيد النقاط الحالي"
    )
    lifetime_points = models.IntegerField(
        default=0,
        verbose_name="إجمالي النقاط المكتسبة تاريخياً"
    )
    total_cards_used = models.IntegerField(
        default=0,
        verbose_name="إجمالي الكروت المستخدمة"
    )
    mac_address = models.CharField(
        max_length=17,
        null=True,
        blank=True,
        validators=[mac_validator],
        verbose_name="عنوان الـ MAC للجهاز"
    )
    joined_network_at = models.DateField(
        null=True,
        blank=True,
        verbose_name="تاريخ الانضمام للشبكة"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاريخ التحديث"
    )

    class Meta:
        db_table = "user_profiles"
        verbose_name = "ملف المستخدم"
        verbose_name_plural = "ملفات المستخدمين (User Profiles)"
        constraints = [
            models.CheckConstraint(
                condition=Q(points_balance__gte=0),
                name="chk_profiles_points_balance"
            ),
            models.CheckConstraint(
                condition=Q(lifetime_points__gte=0),
                name="chk_profiles_lifetime_points"
            ),
            models.CheckConstraint(
                condition=Q(total_cards_used__gte=0),
                name="chk_profiles_total_cards"
            ),
        ]

    def __str__(self):
        return f"ملف: {self.user.username} - رصيد: {self.points_balance}"


class AuthToken(models.Model):
    """4. رموز التحقق والـ OTP وإعادة التعيين (Auth Tokens)"""

    class Purpose(models.TextChoices):
        EMAIL_VERIFICATION = "email_verification", "تأكيد البريد الإلكتروني"
        LOGIN_OTP = "login_otp", "رمز تسجيل الدخول (OTP)"
        PASSWORD_RESET = "password_reset", "إعادة تعيين كلمة المرور"
        EMAIL_CHANGE = "email_change", "تغيير البريد الإلكتروني"

    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="auth_tokens",
        db_column="user_id",
        verbose_name="المستخدم"
    )
    purpose = models.CharField(
        max_length=30,
        choices=Purpose.choices,
        verbose_name="الغرض من الرمز"
    )
    target_email = models.EmailField(
        max_length=255,
        verbose_name="البريد المستهدف"
    )
    token_hash = models.CharField(
        max_length=128,
        db_index=True,
        verbose_name="تجزئة الرمز (Token Hash)"
    )
    attempts = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="المحاولات الحالية"
    )
    max_attempts = models.PositiveSmallIntegerField(
        default=5,
        verbose_name="الحد الأقصى للمحاولات"
    )
    expires_at = models.DateTimeField(
        db_index=True,
        verbose_name="تاريخ انتهاء الصلاحية"
    )
    used_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ الاستخدام"
    )
    is_invalidated = models.BooleanField(
        default=False,
        verbose_name="ملغي يدوياً"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="عنوان الـ IP"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )

    class Meta:
        db_table = "auth_tokens"
        verbose_name = "رمز التحقق (Auth Token)"
        verbose_name_plural = "رموز التحقق (Auth Tokens)"
        constraints = [
            models.CheckConstraint(
                condition=Q(attempts__gte=0) & Q(max_attempts__gt=0) & Q(attempts__lte=F("max_attempts")),
                name="chk_auth_tokens_attempts"
            ),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.get_purpose_display()}"