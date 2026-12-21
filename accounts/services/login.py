import logging

from django.contrib.auth import login
from django.http import HttpRequest

from accounts.models import User
from core.models import AuditLog

logger = logging.getLogger(__name__)

# هذه الدالة نفس الدالة تبعك في logout.py تماما
def _log_login(request: HttpRequest, action: str, user_id: int | None, new_values: dict) -> None:
    """حفظ حدث تسجيل الدخول في جدول audit_logs بنفس أسلوب logout.py."""
    #محاوولة قراءة عنوان ال ip الحقيقي للعميل اذا كان السيرفر خلف البروكسي او load balancer
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        #ترويسة البروتوكول
        ip = x_forwarded_for.split(",")[0].strip()
    else:
        #اذا لم نجد الترويسه ناخذ عنوان ال ip المباشر من الاتصال
        ip = request.META.get("REMOTE_ADDR")

    raw_user_agent = request.META.get("HTTP_USER_AGENT", "")
    user_agent = raw_user_agent[:255] if raw_user_agent else None

    try:
        AuditLog.objects.create(
            actor_id=user_id if action == "LOGIN" else None,
            action=action,
            target_table="users",
            target_id=user_id,
            old_values=None,
            new_values=new_values,
            ip_address=ip,
            user_agent=user_agent,
        )
    except Exception as error:
        logger.error(
            f"Failed to log login action: action={action}, user_id={user_id}, ip={ip}, error={str(error)}"
        )


def login_user(request: HttpRequest, identifier: str, password: str) -> dict:
    """التحقق من بيانات المستخدم (اسم المستخدم أو البريد الإلكتروني) وحالة حسابه ثم فتح جلسة الدخول.

    المعاملات:
        request: كائن طلب HTTP الحالي لإنشاء الجلسة وتسجيل بيانات التدقيق.
        identifier: اسم المستخدم أو البريد الإلكتروني.
        password: كلمة المرور كما أدخلها المستخدم (دون تعديل حالة الأحرف أو المسافات).

    القيمة المرجعة (dict):
        - عند النجاح: {"success": True, "user": user}
        - عند الفشل: {"success": False, "reason": "<السبب>"}
          الأسباب المحتملة:
            * "missing_fields": أحد الحقول فارغ.
            * "invalid_credentials": الحساب غير موجود أو كلمة المرور خاطئة.
            * "pending": الحساب بانتظار تأكيد البريد الإلكتروني (يُرجع "user" أيضاً).
            * "banned": الحساب محظور.
            * "inactive": الحساب معطّل أو بحالة أخرى غير نشطة.
    """
    # 1. تنظيف المعرّف وتوحيد حالته (كلمة المرور تبقى كما هي لأنها حساسة للأحرف والمسافات)
    identifier = (identifier or "").strip().lower()

    # 2. التحقق المبكر من عدم فراغ الحقول قبل الاستعلام من قاعدة البيانات
    if not identifier or not password:
        return {"success": False, "reason": "missing_fields"}

    # 3. البحث عن المستخدم عبر البريد الإلكتروني (إن احتوى على @) أو اسم المستخدم
    if "@" in identifier:
        user = User.objects.filter(email=identifier).first()
    else:
        user = User.objects.filter(username=identifier).first()

    # 4. التحقق من وجود المستخدم وصحة كلمة المرور مع توحيد رسالة الفشل لمنع كشف وجود الحسابات
    if user is None or not user.check_password(password):
        _log_login(
            request,
            action="LOGIN_FAILED",
            user_id=user.id if user else None,
            new_values={"reason": "invalid_credentials", "identifier": identifier[:100]},
        )
        return {"success": False, "reason": "invalid_credentials"}

    # 5. فحص حالة الحساب بعد صحة كلمة المرور فقط (pending / banned / inactive)
    if user.status == User.Status.PENDING:
        _log_login(
            request,
            action="LOGIN_BLOCKED",
            user_id=user.id,
            new_values={"reason": "pending"},
        )
        return {"success": False, "reason": "pending", "user": user}

    if user.status == User.Status.BANNED:
        _log_login(
            request,
            action="LOGIN_BLOCKED",
            user_id=user.id,
            new_values={"reason": "banned"},
        )
        return {"success": False, "reason": "banned"}

    if user.status != User.Status.ACTIVE:
        _log_login(
            request,
            action="LOGIN_BLOCKED",
            user_id=user.id,
            new_values={"reason": "inactive"},
        )
        return {"success": False, "reason": "inactive"}

    # 6. فتح جلسة الدخول وتحديث last_login تلقائياً ثم توثيق الحدث في audit_logs
    login(request, user)
    _log_login(
        request,
        action="LOGIN",
        user_id=user.id,
        new_values={"status": "logged_in"},
    )
    return {"success": True, "user": user}