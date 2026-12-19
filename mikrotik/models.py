from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import Q
from django.db.models.functions import Lower

from .crypto import encrypt_password, decrypt_password


class MikrotikRouter(models.Model):
    """إعدادات ربط راوترات المايكروتك (MikroTik Routers v6 / v7)"""

    class ApiProtocol(models.TextChoices):
        API = "api", "RouterOS Socket API (Port 8728)"
        API_SSL = "api_ssl", "RouterOS Socket API SSL (Port 8729)"
        REST_HTTP = "rest_http", "RouterOS v7 REST API (HTTP)"
        REST_HTTPS = "rest_https", "RouterOS v7 REST API (HTTPS)"

    id = models.AutoField(primary_key=True)
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="اسم الراوتر التعريفي"
    )
    host = models.CharField(
        max_length=255,
        verbose_name="عنوان الـ IP أو الدومين"
    )
    api_port = models.PositiveIntegerField(
        default=8728,
        validators=[MinValueValidator(1), MaxValueValidator(65535)],
        verbose_name="منفذ الاتصال (Port)"
    )
    api_protocol = models.CharField(
        max_length=20,
        choices=ApiProtocol.choices,
        default=ApiProtocol.API,
        verbose_name="بروتوكول الاتصال"
    )
    ros_major_version = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        choices=[(6, "RouterOS v6"), (7, "RouterOS v7")],
        verbose_name="الإصدار الرئيسي (Major Version)"
    )
    routeros_version = models.CharField(
        max_length=30,
        null=True,
        blank=True,
        verbose_name="الإصدار الدقيق للنظام"
    )
    use_legacy_login = models.BooleanField(
        default=False,
        verbose_name="استخدام طريقة الدخول القديمة (Legacy Login < v6.43)"
    )
    verify_ssl = models.BooleanField(
        default=False,
        verbose_name="التحقق من شهادة SSL"
    )
    username = models.CharField(
        max_length=100,
        verbose_name="اسم مستخدم الـ API"
    )
    encrypted_password = models.TextField(
        verbose_name="كلمة المرور المشفرة"
    )
    hotspot_server = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="اسم سيرفر الهوتسبوت (إن وجد)"
    )
    timeout_seconds = models.PositiveSmallIntegerField(
        default=10,
        validators=[MinValueValidator(1), MaxValueValidator(120)],
        verbose_name="مهلة الاتصال بالثواني (Timeout)"
    )
    is_default = models.BooleanField(
        default=False,
        verbose_name="الراوتر الافتراضي للعمليات"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط"
    )
    last_connected_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="آخر اتصال ناجح"
    )
    last_error = models.TextField(
        null=True,
        blank=True,
        verbose_name="تفاصيل آخر خطأ اتصال"
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="updated_by",
        related_name="updated_mikrotik_routers",
        verbose_name="آخر تعديل بواسطة"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإضافة"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاريخ التحديث"
    )

    class Meta:
        db_table = "mikrotik_routers"
        verbose_name = "راوتر مايكروتك"
        verbose_name_plural = "راوترات المايكروتك (MikroTik Routers)"
        constraints = [
            models.CheckConstraint(
                condition=Q(api_port__range=(1, 65535)),
                name="chk_mikrotik_port"
            ),
            models.CheckConstraint(
                condition=Q(timeout_seconds__range=(1, 120)),
                name="chk_mikrotik_timeout"
            ),
            models.CheckConstraint(
                condition=Q(ros_major_version__isnull=True) | Q(ros_major_version__in=[6, 7]),
                name="chk_mikrotik_ros_major"
            ),
            # منع بروتوكولات REST مع إصدار v6
            models.CheckConstraint(
                condition=Q(ros_major_version__isnull=True) | ~Q(ros_major_version=6) | Q(api_protocol__in=["api", "api_ssl"]),
                name="chk_mikrotik_v6_no_rest"
            ),
            # راوتر افتراضي واحد فقط
            models.UniqueConstraint(
                fields=["is_default"],
                condition=Q(is_default=True),
                name="uq_mikrotik_default_router"
            ),
        ]

    def __str__(self):
        default_tag = " [الافتراضي]" if self.is_default else ""
        return f"{self.name} ({self.host}:{self.api_port}){default_tag}"

    def set_plain_password(self, raw_password: str):
        """تشفير وتعيين كلمة المرور."""
        self.encrypted_password = encrypt_password(raw_password)

    def get_plain_password(self) -> str:
        """فك تشفير كلمة المرور واسترجاعها."""
        return decrypt_password(self.encrypted_password)

    def clean(self):
        super().clean()
        if self.host:
            self.host = self.host.strip()
        if self.name:
            self.name = self.name.strip()


class MikrotikCardProfile(models.Model):
    """بروفايلات كروت المايكروتك (User Manager Profiles & Point Rules)"""
    id = models.AutoField(primary_key=True)
    router = models.ForeignKey(
        MikrotikRouter,
        on_delete=models.CASCADE,
        related_name="card_profiles",
        db_column="router_id",
        verbose_name="الراوتر التابع له"
    )
    profile_name = models.CharField(
        max_length=100,
        verbose_name="اسم البروفايل في الراوتر"
    )
    points_reward = models.PositiveIntegerField(
        default=0,
        verbose_name="النقاط المكتسبة عند تفعيل الكرت"
    )
    price_money = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0.00)],
        verbose_name="السعر النقدي الفعلي للكرت"
    )
    description = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="وصف البروفايل"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط"
    )
    last_synced_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="آخر مزامنة"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاريخ التحديث"
    )

    class Meta:
        db_table = "mikrotik_card_profiles"
        verbose_name = "بروفايل كروت المايكروتك"
        verbose_name_plural = "بروفايلات كروت المايكروتك (Card Profiles)"
        constraints = [
            models.CheckConstraint(
                condition=Q(points_reward__gte=0),
                name="chk_mk_profiles_points"
            ),
            models.CheckConstraint(
                condition=Q(price_money__isnull=True) | Q(price_money__gte=0),
                name="chk_mk_profiles_price"
            ),
            # منع تكرار نفس اسم البروفايل لنفس الراوتر Case-Insensitive
            models.UniqueConstraint(
                fields=["router", "profile_name"],
                name="uq_mk_profiles_router_name"
            ),
        ]
        indexes = [
            models.Index(
                fields=["profile_name"],
                name="idx_mk_profiles_lookup",
                condition=Q(is_active=True)
            ),
        ]

    def __str__(self):
        return f"{self.profile_name} @ {self.router.name} ({self.points_reward} نقطة)"

    def clean(self):
        super().clean()
        if self.profile_name:
            self.profile_name = self.profile_name.strip()