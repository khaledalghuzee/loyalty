from django.db import models
from django.conf import settings
from django.db.models import Q, F


class PointTransaction(models.Model):
    """11. سجل حركات النقاط - دفتر الأستاذ (Point Transactions Ledger)"""

    class Type(models.TextChoices):
        EARNED_CARD = "earned_card", "مكتسبة: شحن كرت شبكة"
        EARNED_REFERRAL = "earned_referral", "مكتسبة: مكافأة دعوة صديق"
        EARNED_REWARD = "earned_reward", "مكتسبة: جائزة مستوى أو إنجاز"
        SPENT_PURCHASE = "spent_purchase", "مستهلكة: شراء كرت بالنقاط"
        TRANSFER_SENT = "transfer_sent", "محولة: إرسال نقاط لمستخدم"
        TRANSFER_RECEIVED = "transfer_received", "واردة: استلام نقاط من مستخدم"
        TRANSFER_REVERSED = "transfer_reversed", "مرتجعة: عكس عملية تحويل"
        ADMIN_ADJUSTMENT = "admin_adjustment", "تسوية إدارية"

    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="point_transactions",
        db_column="user_id",
        verbose_name="المستخدم صاحب الحساب"
    )
    amount = models.IntegerField(
        verbose_name="قيمة الحركة (+ أو -)"
    )
    balance_after = models.IntegerField(
        verbose_name="الرصيد بعد الحركة"
    )
    type = models.CharField(
        max_length=30,
        choices=Type.choices,
        verbose_name="نوع الحركة"
    )
    reference_type = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name="نوع المرجع (مثال: card_purchase, transfer)"
    )
    reference_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name="معرف السجل المرجعي (Reference ID)"
    )
    description = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="بيان الحركة / الوصف"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="تاريخ ووقت القيد"
    )

    class Meta:
        db_table = "point_transactions"
        verbose_name = "حركة نقاط"
        verbose_name_plural = "سجل حركات النقاط (Financial Ledger)"
        ordering = ["-created_at"]
        constraints = [
            # منع الحركات الصفرية
            models.CheckConstraint(
                condition=~Q(amount=0),
                name="chk_tx_amount_nonzero"
            ),
            # الرصيد بعد الحركة لا يمكن أن يكون سالباً
            models.CheckConstraint(
                condition=Q(balance_after__gte=0),
                name="chk_tx_balance_after"
            ),
            # التحقق الصارم من إشارة المبلغ حسب نوع الحركة المالية
            models.CheckConstraint(
                condition=(
                    Q(
                        type__in=[
                            "earned_card",
                            "earned_referral",
                            "earned_reward",
                            "transfer_received"
                        ],
                        amount__gt=0
                    ) |
                    Q(
                        type__in=[
                            "spent_purchase",
                            "transfer_sent"
                        ],
                        amount__lt=0
                    ) |
                    (
                        Q(type__in=["transfer_reversed", "admin_adjustment"]) &
                        ~Q(amount=0)
                    )
                ),
                name="chk_tx_sign_matches_type"
            ),
            # إما وجود نوع المرجع ورقمه معاً أو غيابهما معاً
            models.CheckConstraint(
                condition=(
                    (Q(reference_type__isnull=True) & Q(reference_id__isnull=True)) |
                    (Q(reference_type__isnull=False) & Q(reference_id__isnull=False))
                ),
                name="chk_tx_reference_pair"
            ),
        ]
        indexes = [
            models.Index(
                fields=["user", "-created_at"],
                name="idx_point_tx_user_date"
            ),
            models.Index(
                fields=["reference_type", "reference_id"],
                name="idx_point_tx_reference",
                condition=Q(reference_type__isnull=False)
            ),
        ]

    def __str__(self):
        sign = "+" if self.amount > 0 else ""
        return f"قيد #{self.id}: {self.user.username} ({sign}{self.amount}) - رصيد: {self.balance_after}"


class PointTransfer(models.Model):
    """12. عمليات تحويل النقاط بين الحسابات واقتطاع الرسوم (Point Transfers)"""

    class Status(models.TextChoices):
        COMPLETED = "completed", "مكتمل"
        FAILED = "failed", "فاشل"
        REVERSED = "reversed", "تم عكس التحويل"

    id = models.BigAutoField(primary_key=True)
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="sent_transfers",
        db_column="sender_id",
        verbose_name="المرسل"
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="received_transfers",
        db_column="receiver_id",
        verbose_name="المستلم"
    )
    amount = models.IntegerField(
        verbose_name="المبلغ الإجمالي المحول"
    )
    fee_points = models.IntegerField(
        default=0,
        verbose_name="رسوم التحويل المقتطعة"
    )
    net_received = models.IntegerField(
        verbose_name="الصافي الواصل للمستلم"
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.COMPLETED,
        verbose_name="حالة التحويل"
    )
    notes = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="ملاحظات التحويل"
    )
    reversed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ ووقت العكس"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="تاريخ ووقت التحويل"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاريخ التحديث"
    )

    class Meta:
        db_table = "point_transfers"
        verbose_name = "عملية تحويل نقاط"
        verbose_name_plural = "تحويلات النقاط (Point Transfers)"
        ordering = ["-created_at"]
        constraints = [
            # منع التحويل لنفس الحساب
            models.CheckConstraint(
                condition=~Q(sender=F("receiver")),
                name="chk_transfers_no_self"
            ),
            # ضبط الحسابات المالية بدقة
            models.CheckConstraint(
                condition=(
                    Q(amount__gt=0) &
                    Q(fee_points__gte=0) &
                    Q(net_received__gt=0) &
                    Q(net_received=F("amount") - F("fee_points"))
                ),
                name="chk_transfers_amounts"
            ),
            # شرط توافق حالة العكس مع تاريخ العكس
            models.CheckConstraint(
                condition=(
                    (Q(status="reversed") & Q(reversed_at__isnull=False)) |
                    (~Q(status="reversed") & Q(reversed_at__isnull=True))
                ),
                name="chk_transfers_reversed_at"
            ),
        ]
        indexes = [
            models.Index(
                fields=["sender", "-created_at"],
                name="idx_pt_transfers_sender_date",  # 27 حرفاً (صالح)
            ),
            models.Index(
                fields=["receiver", "-created_at"],
                name="idx_pt_transfers_rcvr_date",    # 25 حرفاً (صالح)
            ),
        ]

    def __str__(self):
        return f"تحويل #{self.id}: من {self.sender.username} إلى {self.receiver.username} ({self.amount} نقطة)"