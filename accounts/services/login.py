import logging

from django.contrib.auth import login
from django.http import HttpRequest

from accounts.models import User
from core.models import AuditLog

logger = logging.getLogger(__name__)


def _log_login(request: HttpRequest, action: str, user_id: int | None, new_values: dict) -> None:
    """حفظ حدث تسجيل الدخول في جدول audit_logs بنفس أسلوب logout.py."""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
    else:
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
    """التحقق من بيانات المستخدم وحالة حسابه ثم فتح جلسة الدخول."""
    identifier = (identifier or "").strip().lower()

    if not identifier or not password:
        return {"success": False, "reason": "missing_fields"}

    if "@" in identifier:
        user = User.objects.filter(email=identifier).first()
    else:
        user = User.objects.filter(username=identifier).first()

    if user is None or not user.check_password(password):
        _log_login(
            request,
            action="LOGIN_FAILED",
            user_id=user.id if user else None,
            new_values={"reason": "invalid_credentials", "identifier": identifier[:100]},
        )
        return {"success": False, "reason": "invalid_credentials"}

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

    login(request, user)
    _log_login(
        request,
        action="LOGIN",
        user_id=user.id,
        new_values={"status": "logged_in"},
    )
    return {"success": True, "user": user}