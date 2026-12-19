from django.db import models
from django.conf import settings
from django.db.models import Q


class Ticket(models.Model):
    """16. بلاغات الأعطال وتذاكر الدعم الفني (Tickets)"""

    class TicketType(models.TextChoices):
        SLOW_INTERNET = "slow_internet", "بطء في الإنترنت"
        DISCONNECTION = "disconnection", "انقطاع متكرر للخدمة"
        LOGIN_ISSUE = "login_issue", "مشكلة في تسجيل الدخول"
        BILLING = "billing", "استفسار أو مشكلة مالية / كروت"
        OTHER = "other", "أخرى"

    class Status(models.TextChoices):
        OPEN = "open", "مفتوحة"
        IN_PROGRESS = "in_progress", "قيد المعالجة"
        RESOLVED = "resolved", "تم الحل"
        CLOSED = "closed", "مغلقة"

    class Priority(models.TextChoices):
        LOW = "low", "منخفضة"
        MEDIUM = "medium", "متوسطة"
        HIGH = "high", "مرتفعة"
        URGENT = "urgent", "حرجة / طارئة"

    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tickets_opened",
        db_column="user_id",
        verbose_name="مقدم البلاغ"
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets_assigned",
        db_column="assigned_to_id",
        verbose_name="المسؤول عن المعالجة"
    )
    type = models.CharField(
        max_length=30,
        choices=TicketType.choices,
        verbose_name="نوع البلاغ"
    )
    subject = models.CharField(
        max_length=150,
        verbose_name="عنوان البلاغ"
    )
    description = models.TextField(
        verbose_name="تفاصيل المشكلة"
    )
    location_ap = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="نقطة البث / البرج المتصل به (AP)"
    )
    attachment_url = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name="رابط مرفق أو لقطة شاشة"
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        verbose_name="حالة التذكرة"
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name="الأولوية"
    )
    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ ووقت الحل"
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
        db_table = "tickets"
        verbose_name = "تذكرة دعم فني"
        verbose_name_plural = "تذاكر الدعم الفني (Tickets)"
        ordering = ["-created_at"]
        constraints = [
            # شرط توافق توقيت الحل مع حالة التذكرة
            models.CheckConstraint(
                condition=(
                    (Q(status__in=["resolved", "closed"]) & Q(resolved_at__isnull=False)) |
                    (Q(status__in=["open", "in_progress"]) & Q(resolved_at__isnull=True))
                ),
                name="chk_tickets_resolved_at"
            ),
        ]
        indexes = [
            models.Index(
                fields=["user", "-created_at"],
                name="idx_tickets_user_date"
            ),
            # طابور التذاكر النشطة المفتوحة
            models.Index(
                fields=["priority", "-created_at"],
                name="idx_tickets_active_queue",
                condition=Q(status__in=["open", "in_progress"])
            ),
            # تذاكر المشرف المسندة إليه
            models.Index(
                fields=["assigned_to", "status"],
                name="idx_tickets_assigned",
                condition=Q(assigned_to__isnull=False)
            ),
        ]

    def __str__(self):
        return f"تذكرة #{self.id}: {self.subject} ({self.get_status_display()})"

    def clean(self):
        super().clean()
        if self.subject:
            self.subject = self.subject.strip()
        if self.description:
            self.description = self.description.strip()


class TicketReply(models.Model):
    """17. تعليقات وردود البلاغات (Ticket Replies)"""
    id = models.BigAutoField(primary_key=True)
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name="replies",
        db_column="ticket_id",
        verbose_name="التذكرة"
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ticket_replies",
        db_column="sender_id",
        verbose_name="صاحب الرد"
    )
    message = models.TextField(
        default="",
        verbose_name="نص الرد"
    )
    attachment_url = models.CharField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name="رابط مرفق إن وجد"
    )
    is_internal_note = models.BooleanField(
        default=False,
        verbose_name="ملاحظة داخلية للمشرفين فقط (مخفية عن العميل)"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ ووقت الرد"
    )

    class Meta:
        db_table = "ticket_replies"
        verbose_name = "رد على تذكرة"
        verbose_name_plural = "ردود التذاكر (Ticket Replies)"
        ordering = ["created_at"]
        indexes = [
            models.Index(
                fields=["ticket", "created_at"],
                name="idx_replies_ticket_date"  # 23 حرفاً
            ),
            models.Index(
                fields=["sender"],
                name="idx_ticket_replies_sender",
                condition=Q(sender__isnull=False)
            ),
        ]

    def __str__(self):
        author = self.sender.username if self.sender else "النظام"
        return f"رد من {author} على تذكرة #{self.ticket_id}"


class Notification(models.Model):
    """18. الإشعارات والتنبيهات الموجهة للمستخدم (Notifications)"""
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        db_column="user_id",
        verbose_name="المستخدم"
    )
    title = models.CharField(
        max_length=100,
        verbose_name="عنوان الإشعار"
    )
    message = models.TextField(
        verbose_name="نص الإشعار"
    )
    type = models.CharField(
        max_length=50,
        verbose_name="نوع الإشعار (مثال: reward, ticket, points)"
    )
    reference_id = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name="معرف الكيان المرجعي (إن وجد)"
    )
    is_read = models.BooleanField(
        default=False,
        verbose_name="تمت القراءة"
    )
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاريخ ووقت القراءة"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاريخ ووقت الإرسال"
    )

    class Meta:
        db_table = "notifications"
        verbose_name = "إشعار"
        verbose_name_plural = "صندوق الإشعارات (Notifications)"
        ordering = ["-created_at"]
        constraints = [
            # شرط توافق القراءة مع تاريخ القراءة
            models.CheckConstraint(
                condition=(
                    (Q(is_read=True) & Q(read_at__isnull=False)) |
                    (Q(is_read=False) & Q(read_at__isnull=True))
                ),
                name="chk_notifications_read_at"
            ),
        ]
        indexes = [
            # الإشعارات غير المقروءة لعداد الجرس
            models.Index(
                fields=["user"],
                name="idx_notifications_user_unread",
                condition=Q(is_read=False)
            ),
            # السجل العام للإشعارات
            models.Index(
                fields=["user", "-created_at"],
                name="idx_notifications_user_feed"
            ),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.title} ({'مقروء' if self.is_read else 'غير مقروء'})"