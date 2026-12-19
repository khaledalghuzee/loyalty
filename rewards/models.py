from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import Q, F


class Reward(models.Model):
    """3. قواعد الجوائز والمكافآت التلقائية (Rewards Rules)"""

    class RewardType(models.TextChoices):
        POINTS = "points", "نقاط مجانية"
        CARD = "card", "كرت شبكة مجاني"
        DISCOUNT = "discount", "نسبة خصم"
        OTHER = "other", "أخرى"

    class ConditionType(models.TextChoices):
        CARDS_COUNT = "cards_count", "عند استهلاك عدد كروت معين"
        POINTS_ACCUMULATED = "points_accumulated", "عند تجميع نقاط تراكمية"
        REFERRALS_COUNT = "referrals_count", "عند دعوة عدد أصدقاء معين"
        MANUAL = "manual", "منح يدوي عبر الإدارة"

    id = models.AutoField(primary_key=True)
    title = models.CharField(
        max_length=100,
        verbose_name="عنوان الجائزة"
    )
    description = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="وصف الجائزة"
    )
    reward_type = models.CharField(
        max_length=20,
        choices=RewardType.choices,
        verbose_name="نوع المكافأة"
    )
    condition_type = models.CharField(
        max_length=30,
        choices=ConditionType.choices,
        verbose_name="شرط الاستحقاق"
    )
    condition_value = models.IntegerField(
        default=0,
        verbose_name="قيمة الشرط (عدد الكروت / النقاط / الإحالات)"
    )
    reward_value = models.IntegerField(
        null=True,
        blank=True,
        verbose_name="قيمة الجائزة (عدد النقاط أو نسبة الخصم %)"
    )
    reward_package = models.ForeignKey(
        "cards.Package",
        on_delete=models.RESTRICT,
        null=True,
        blank=True,
        db_column="reward_package_id",
        related_name="rewards_as_gift",
        verbose_name="باقة الكرت المجاني (إن كان نوع الجائزة كرت)"
    )
    is_repeatable = models.BooleanField(
        default=False,
        verbose_name="قابلة للتكرار دورياً"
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
        db_table = "rewards"
        verbose_name = "قاعدة مكافأة"
        verbose_name_plural = "قواعد المكافآت (Rewards Rules)"
        constraints = [
            # شرط توافق قيمة الشرط مع نوع الشرط
            models.CheckConstraint(
                condition=(
                    (Q(condition_type="manual") & Q(condition_value=0)) |
                    (~Q(condition_type="manual") & Q(condition_value__gt=0))
                ),
                name="chk_rewards_condition"
            ),
            # شرط ضبط حمولة الجائزة حسب نوعها
            models.CheckConstraint(
                condition=(
                    (Q(reward_type="points") & Q(reward_value__isnull=False) & Q(reward_value__gt=0) & Q(reward_package__isnull=True)) |
                    (Q(reward_type="discount") & Q(reward_value__isnull=False) & Q(reward_value__range=(1, 100)) & Q(reward_package__isnull=True)) |
                    (Q(reward_type="card") & Q(reward_package__isnull=False) & Q(reward_value__isnull=True)) |
                    (Q(reward_type="other") & Q(reward_package__isnull=True))
                ),
                name="chk_rewards_payload"
            ),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_reward_type_display()})"


class Referral(models.Model):
    """7. دعوات الأصدقاء ومكافآتها (Referrals)"""

    class Status(models.TextChoices):
        PENDING = "pending", "معلقة (في انتظار إتمام الشروط)"
        COMPLETED = "completed", "مكتملة (تم منح المكافأة)"
        CANCELLED = "cancelled", "ملغية"

    id = models.BigAutoField(primary_key=True)
    referrer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="referrals_initiated",
        db_column="referrer_id",
        verbose_name="صاحب الدعوة"
    )
    referred_user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="referral_record",
        db_column="referred_user_id",
        verbose_name="المستخدم المدعو"
    )
    reward_points = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="نقاط المكافأة"
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="حالة الإحالة"
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ اكتمال شروط الإحالة"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ الدعوة"
    )

    class Meta:
        db_table = "referrals"
        verbose_name = "إحالة صديق"
        verbose_name_plural = "دعوات الأصدقاء (Referrals)"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(referrer=F("referred_user")),
                name="chk_referrals_no_self"
            ),
            models.CheckConstraint(
                condition=Q(reward_points__gte=0),
                name="chk_referrals_points"
            ),
            models.CheckConstraint(
                condition=(
                    (Q(status="completed") & Q(completed_at__isnull=False)) |
                    (~Q(status="completed") & Q(completed_at__isnull=True))
                ),
                name="chk_referrals_completed_at"
            ),
        ]
        indexes = [
            models.Index(
                fields=["referrer", "status"],
                name="idx_referrals_referrer_status"
            ),
        ]

    def __str__(self):
        return f"إحالة: {self.referrer.username} دعا {self.referred_user.username} ({self.get_status_display()})"


class UserReward(models.Model):
    """13. سجل استلام الجوائز الممنوحة للمستخدمين (User Rewards)"""

    class Status(models.TextChoices):
        AVAILABLE = "available", "متاحة للاستخدام"
        REDEEMED = "redeemed", "تم استلامها / استخدامها"
        EXPIRED = "expired", "منتهية الصلاحية"
        CANCELLED = "cancelled", "ملغية"

    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="earned_rewards",
        db_column="user_id",
        verbose_name="المستخدم"
    )
    reward = models.ForeignKey(
        Reward,
        on_delete=models.RESTRICT,
        related_name="claimed_by_users",
        db_column="reward_id",
        verbose_name="المكافأة"
    )
    granted_by_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="manually_granted_rewards",
        db_column="granted_by_admin_id",
        verbose_name="ممنوحة يدوياً بواسطة"
    )
    milestone_achieved = models.IntegerField(
        null=True,
        blank=True,
        verbose_name="الإنجاز المحقق (رقم الكرت أو النقاط)"
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
        verbose_name="حالة الجائزة"
    )
    card_purchase = models.ForeignKey(
        "cards.CardPurchase",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reward_source",
        db_column="card_purchase_id",
        verbose_name="فاتورة الكرت المصروف كهدية"
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ انتهاء صلاحية الجائزة"
    )
    redeemed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ ووقت الاستخدام"
    )
    notes = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="ملاحظات"
    )
    granted_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ المنح"
    )

    class Meta:
        db_table = "user_rewards"
        verbose_name = "جائزة ممنوحة لمستخدم"
        verbose_name_plural = "سجل جوائز المستخدمين (User Rewards)"
        ordering = ["-granted_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(milestone_achieved__isnull=True) | Q(milestone_achieved__gt=0),
                name="chk_user_rewards_milestone"
            ),
            models.CheckConstraint(
                condition=Q(expires_at__isnull=True) | Q(expires_at__gt=F("granted_at")),
                name="chk_user_rewards_expires"
            ),
            models.CheckConstraint(
                condition=(
                    (Q(status="redeemed") & Q(redeemed_at__isnull=False)) |
                    (~Q(status="redeemed") & Q(redeemed_at__isnull=True))
                ),
                name="chk_user_rewards_redeemed_at"
            ),
            # قيد فريد لمنع تكرار نفس الإنجاز للمستخدم لنفس الجائزة
            models.UniqueConstraint(
                fields=["user", "reward", "milestone_achieved"],
                condition=Q(milestone_achieved__isnull=False),
                name="uq_user_rewards_milestone"
            ),
        ]
        indexes = [
            models.Index(
                fields=["user", "status", "-granted_at"],
                name="idx_user_rewards_user_status"
            ),
            models.Index(
                fields=["reward"],
                name="idx_user_rewards_reward"
            ),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.reward.title} ({self.get_status_display()})"


class Discount(models.Model):
    """14. الخصميات والعروض الترويجية المؤقتة (Discounts)"""
    id = models.AutoField(primary_key=True)
    title = models.CharField(
        max_length=100,
        verbose_name="عنوان العرض / الخصم"
    )
    package = models.ForeignKey(
        "cards.Package",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="package_id",
        related_name="discounts",
        verbose_name="الباقة المستهدفة (اتركه فارغاً لكل الباقات)"
    )
    min_tier = models.ForeignKey(
        "accounts.Tier",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="min_tier_id",
        related_name="discounts",
        verbose_name="الحد الأدنى لفئة الولاء المستفيدة"
    )
    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0.01), MaxValueValidator(100.00)],
        verbose_name="نسبة الخصم %"
    )
    is_stackable = models.BooleanField(
        default=False,
        verbose_name="قابل للدمج مع خصم فئة المستخدم (Tier)"
    )
    starts_at = models.DateTimeField(
        verbose_name="تاريخ ووقت بدء العرض"
    )
    ends_at = models.DateTimeField(
        verbose_name="تاريخ ووقت انتهاء العرض"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="نشط"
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
        db_table = "discounts"
        verbose_name = "عرض ترويجي / خصم"
        verbose_name_plural = "العروض والخصومات (Discounts)"
        ordering = ["-starts_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(discount_percent__gt=0) & Q(discount_percent__lte=100),
                name="chk_discounts_percent"
            ),
            models.CheckConstraint(
                condition=Q(ends_at__gt=F("starts_at")),
                name="chk_discounts_dates"
            ),
        ]
        indexes = [
            models.Index(
                fields=["starts_at", "ends_at"],
                name="idx_discounts_active_dates",
                condition=Q(is_active=True)
            ),
            models.Index(
                fields=["package"],
                name="idx_discounts_package",
                condition=Q(package__isnull=False)
            ),
            models.Index(
                fields=["min_tier"],
                name="idx_discounts_tier",
                condition=Q(min_tier__isnull=False)
            ),
        ]

    def __str__(self):
        return f"{self.title} ({self.discount_percent}%)"