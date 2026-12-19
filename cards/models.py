from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import Q, F
from django.db.models.functions import Lower, Upper


class Package(models.Model):
    """2. باقات الإنترنت المتاحة للاستبدال بالنقاط (Packages)"""
    id = models.AutoField(primary_key=True)
    name = models.CharField(
        max_length=100,
        verbose_name="اسم الباقة"
    )
    mikrotik_profile = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="بروفايل المايكروتك المقابل"
    )
    points_cost = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="التكلفة بالنقاط"
    )
    duration_hours = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="مدة الصلاحية (بالساعات)"
    )
    data_limit_mb = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="الحد الأقصى للبيانات (MB)"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشطة"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الإنشاء"
    )

    class Meta:
        db_table = "packages"
        verbose_name = "باقة"
        verbose_name_plural = "باقات الإنترنت (Packages)"
        ordering = ["points_cost"]
        constraints = [
            models.CheckConstraint(
                condition=Q(points_cost__gt=0),
                name="chk_packages_points_cost"
            ),
            models.CheckConstraint(
                condition=Q(duration_hours__gt=0),
                name="chk_packages_duration"
            ),
            models.CheckConstraint(
                condition=Q(data_limit_mb__gt=0),
                name="chk_packages_data_limit"
            ),
            # قيد فريد جزئي لاسم الباقة عندما تكون نشطة (Case-Insensitive)
            models.UniqueConstraint(
                Lower("name"),
                condition=Q(is_active=True),
                name="uq_packages_active_name"
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.points_cost} نقطة)"

    def clean(self):
        super().clean()
        if self.name:
            self.name = self.name.strip()
        if self.mikrotik_profile:
            self.mikrotik_profile = self.mikrotik_profile.strip()


class SystemCard(models.Model):
    """8. كروت النظام الخاصة بالشبكة الجاهزة للاستبدال (System Cards)"""

    class Status(models.TextChoices):
        AVAILABLE = "available", "متاح للشراء"
        SOLD = "sold", "مباع / مستخدم"
        EXPIRED = "expired", "منتهي الصلاحية"
        DISABLED = "disabled", "معطل"

    id = models.BigAutoField(primary_key=True)
    package = models.ForeignKey(
        Package,
        on_delete=models.RESTRICT,
        related_name="system_cards",
        db_column="package_id",
        verbose_name="الباقة التابع لها"
    )
    card_code = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        verbose_name="كود الكرت / اسم المستخدم"
    )
    card_password = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name="كلمة مرور الكرت"
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
        verbose_name="حالة الكرت"
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ انتهاء صلاحية الكرت"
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
        db_table = "system_cards"
        verbose_name = "كرت نظام"
        verbose_name_plural = "كروت النظام (System Cards)"
        constraints = [
            models.CheckConstraint(
                condition=Q(expires_at__isnull=True) | Q(expires_at__gt=F("created_at")),
                name="chk_cards_expires_after_created"
            ),
        ]
        indexes = [
            # فهرس جزئي لتسريع سحب أول كرت متاح عند الشراء
            models.Index(
                fields=["package_id", "id"],
                name="idx_system_cards_available_pkg",
                condition=Q(status="available")
            ),
        ]

    def __str__(self):
        return f"{self.card_code} - {self.package.name} ({self.get_status_display()})"

    def clean(self):
        super().clean()
        if self.card_code:
            self.card_code = self.card_code.strip()


class CardPurchase(models.Model):
    """9. سجلات عمليات شراء الكروت بالنقاط (Card Purchases)"""
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="card_purchases",
        db_column="user_id",
        verbose_name="المشتري"
    )
    package = models.ForeignKey(
        Package,
        on_delete=models.RESTRICT,
        related_name="purchases",
        db_column="package_id",
        verbose_name="الباقة المشتراة"
    )
    system_card = models.OneToOneField(
        SystemCard,
        on_delete=models.RESTRICT,
        related_name="purchase_record",
        db_column="system_card_id",
        verbose_name="الكرت المصروف"
    )
    original_points_cost = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="السعر الأصلي بالنقاط"
    )
    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0.00), MaxValueValidator(100.00)],
        verbose_name="نسبة الخصم المطبقة %"
    )
    points_paid = models.PositiveIntegerField(
        default=0,
        verbose_name="النقاط المدفوعة فعلياً"
    )
    is_free_reward = models.BooleanField(
        default=False,
        verbose_name="مكافأة مجانية بالكامل"
    )
    purchased_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="تاريخ ووقت الشراء"
    )

    class Meta:
        db_table = "card_purchases"
        verbose_name = "عملية شراء كرت"
        verbose_name_plural = "عمليات شراء الكروت (Card Purchases)"
        ordering = ["-purchased_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(original_points_cost__gt=0),
                name="chk_purchases_original_cost"
            ),
            models.CheckConstraint(
                condition=Q(discount_percent__range=(0, 100)),
                name="chk_purchases_discount_percent"
            ),
            models.CheckConstraint(
                condition=Q(points_paid__gte=0) & Q(points_paid__lte=F("original_points_cost")),
                name="chk_purchases_points_paid"
            ),
            models.CheckConstraint(
                condition=Q(is_free_reward=False) | (Q(is_free_reward=True) & Q(points_paid=0)),
                name="chk_purchases_free_reward"
            ),
        ]
        indexes = [
            models.Index(
                fields=["user", "-purchased_at"],
                name="idx_card_purchases_user_date"
            ),
            models.Index(
                fields=["package"],
                name="idx_card_purchases_package"
            ),
        ]

    def __str__(self):
        return f"فاتورة #{self.id}: {self.user.username} - {self.package.name} ({self.points_paid} نقطة)"


class ExternalCardClaim(models.Model):
    """10. سجل استبدال كروت البقالة الخارجية (External Card Claims)"""

    class VerificationMethod(models.TextChoices):
        MIKROTIK_API = "mikrotik_api", "فحص مباشر من راوتر مايكروتك"
        RADIUS = "radius", "فحص عبر راديوس سيرفر"
        MANUAL = "manual", "اعتماد يدوي من الإدارة"
        CSV_IMPORT = "csv_import", "مقارنة مع ملف الكروت المرفوع"

    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="claimed_external_cards",
        db_column="user_id",
        verbose_name="المستخدم"
    )
    card_code = models.CharField(
        max_length=50,
        verbose_name="كود الكرت المدخل"
    )
    mikrotik_profile = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="البروفايل المكتشف للكرت"
    )
    points_earned = models.PositiveIntegerField(
        default=0,
        verbose_name="النقاط المكتسبة"
    )
    verified_via = models.CharField(
        max_length=30,
        choices=VerificationMethod.choices,
        default=VerificationMethod.MIKROTIK_API,
        verbose_name="طريقة التحقق"
    )
    claimed_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="تاريخ ووقت المطالبة"
    )

    class Meta:
        db_table = "external_card_claims"
        verbose_name = "مطالبة كرت بقالة"
        verbose_name_plural = "مطالبات كروت البقالة (External Claims)"
        ordering = ["-claimed_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(points_earned__gte=0),
                name="chk_claims_points"
            ),
            # قيد منع تكرار نفس الكود لجميع المستخدمين نهائياً (Case-Insensitive)
            models.UniqueConstraint(
                Upper("card_code"),
                name="uq_external_claims_card_code"
            ),
        ]
        indexes = [
            models.Index(
                fields=["user", "-claimed_at"],
                name="idx_external_claims_user_date"
            ),
        ]

    def __str__(self):
        return f"مطالبة {self.card_code} بواسطة {self.user.username} (+{self.points_earned} نقطة)"

    def clean(self):
        super().clean()
        if self.card_code:
            self.card_code = self.card_code.strip()
        if self.mikrotik_profile:
            self.mikrotik_profile = self.mikrotik_profile.strip()