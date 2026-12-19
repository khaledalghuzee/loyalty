import json
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.db.models import Q, F
from django.db.models.functions import Coalesce


class SystemSetting(models.Model):
    """5. إعدادات النظام العامة (System Settings)"""

    class ValueType(models.TextChoices):
        STRING = "string", "نصي (String)"
        INTEGER = "integer", "رقم صحيح (Integer)"
        DECIMAL = "decimal", "رقم عشري (Decimal)"
        BOOLEAN = "boolean", "قيمة منطقية (Boolean)"
        JSON = "json", "كائن JSON"

    id = models.AutoField(primary_key=True)
    setting_key = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        verbose_name="مفتاح الإعداد (Key)"
    )
    setting_value = models.TextField(
        verbose_name="قيمة الإعداد"
    )
    value_type = models.CharField(
        max_length=20,
        choices=ValueType.choices,
        default=ValueType.STRING,
        verbose_name="نوع البيانات"
    )
    is_public = models.BooleanField(
        default=False,
        verbose_name="متاح للعامة عبر الـ API (Public)"
    )
    description = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="وصف الإعداد"
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="updated_by",
        related_name="updated_settings",
        verbose_name="آخر تعديل بواسطة"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاريخ التحديث"
    )

    class Meta:
        db_table = "system_settings"
        verbose_name = "إعداد نظام"
        verbose_name_plural = "إعدادات النظام (System Settings)"
        ordering = ["setting_key"]

    def __str__(self):
        return f"{self.setting_key} = {self.setting_value}"

    @property
    def typed_value(self):
        """تحويل القيمة النصية المخزنة تلقائياً إلى نوعها البرمجي الحقيقي في بايثون."""
        val = self.setting_value
        if self.value_type == self.ValueType.INTEGER:
            return int(val)
        elif self.value_type == self.ValueType.DECIMAL:
            return Decimal(val)
        elif self.value_type == self.ValueType.BOOLEAN:
            return val.strip().lower() in ("true", "1", "t", "yes")
        elif self.value_type == self.ValueType.JSON:
            try:
                return json.loads(val)
            except (ValueError, TypeError):
                return {}
        return val


class AuditLog(models.Model):
    """19. سجل تدقيق العمليات الحساسة (Audit Logs)"""
    id = models.BigAutoField(primary_key=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_actions",
        db_column="actor_id",
        verbose_name="المستخدم الفاعل"
    )
    action = models.CharField(
        max_length=100,
        verbose_name="الإجراء المنفذ (مثل: create_router, reverse_transfer)"
    )
    target_table = models.CharField(
        max_length=50,
        verbose_name="الجدول المستهدف"
    )
    target_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name="معرف السجل المستهدف"
    )
    old_values = models.JSONField(
        null=True,
        blank=True,
        verbose_name="القيم السابقة قبل التعديل"
    )
    new_values = models.JSONField(
        null=True,
        blank=True,
        verbose_name="القيم الجديدة بعد التعديل"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="عنوان الـ IP للمنفذ"
    )
    user_agent = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="بيانات المتصفح / العميل (User-Agent)"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ ووقت الإجراء"
    )

    class Meta:
        db_table = "audit_logs"
        verbose_name = "سجل تدقيق"
        verbose_name_plural = "سجلات تدقيق النظام (Audit Logs)"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["target_table", "target_id", "-created_at"],
                name="idx_audit_target"
            ),
            models.Index(
                fields=["actor", "-created_at"],
                name="idx_audit_actor",
                condition=Q(actor__isnull=False)
            ),
            models.Index(
                fields=["-created_at"],
                name="idx_audit_created_at"
            ),
        ]

    def __str__(self):
        actor_name = self.actor.username if self.actor else "النظام"
        return f"{self.created_at:%Y-%m-%d %H:%M} | {actor_name} -> {self.action} ({self.target_table}#{self.target_id})"


class NewsOffer(models.Model):
    """15. الأخبار والعروض والإعلانات (News & Offers)"""

    class Category(models.TextChoices):
        NEWS = "news", "خبر عام"
        OFFER = "offer", "عرض ترويجي"
        MAINTENANCE = "maintenance", "أعمال صيانة وتحديث"
        ALERT = "alert", "تنبيه هام"

    id = models.AutoField(primary_key=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="authored_news",
        db_column="created_by",
        verbose_name="الكاتب / الناشر"
    )
    title = models.CharField(
        max_length=150,
        verbose_name="عنوان الخبر أو الإعلان"
    )
    content = models.TextField(
        verbose_name="محتوى الخبر / التفاصيل"
    )
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.NEWS,
        verbose_name="التصنيف"
    )
    image_url = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name="رابط الصورة البارزة"
    )
    is_published = models.BooleanField(
        default=False,
        verbose_name="منشور للجمهور"
    )
    published_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ النشر"
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ انتهاء صلاحية العرض"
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
        db_table = "news_offers"
        verbose_name = "خبر / إعلان"
        verbose_name_plural = "الأخبار والعروض (News & Offers)"
        ordering = ["-created_at"]
        constraints = [
            # شرط اكتمال تاريخ النشر إذا كان منشوراً
            models.CheckConstraint(
                condition=Q(is_published=False) | Q(published_at__isnull=False),
                name="chk_news_published_at"
            ),
            # شرط انتهاء الصلاحية بعد تاريخ النشر أو الإنشاء
            models.CheckConstraint(
                condition=(
                    Q(expires_at__isnull=True) |
                    Q(expires_at__gt=Coalesce("published_at", "created_at"))
                ),
                name="chk_news_expires_at"
            ),
        ]
        indexes = [
            models.Index(
                fields=["-published_at", "expires_at"],
                name="idx_news_published_feed",  # 23 حرفاً لتفادي models.E034
                condition=Q(is_published=True)
            ),
            models.Index(
                fields=["category"],
                name="idx_news_offers_category",
                condition=Q(is_published=True)
            ),
        ]

    def __str__(self):
        return f"[{self.get_category_display()}] {self.title}"

    def clean(self):
        super().clean()
        if self.title:
            self.title = self.title.strip()
        if self.content:
            self.content = self.content.strip()