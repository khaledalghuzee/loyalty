import logging
from core.models import AuditLog  # استيراد نموذج السجلات
from django.contrib.auth import logout
from django.http import HttpRequest

logger = logging.getLogger(__name__)


def logout_user(request: HttpRequest) -> bool:
    """تسجيل خروج المستخدم الحالي، وحفظ بيانات العملية في جدول audit_logs،
    وإرجاع حالة نجاح العملية.
    """
    user = request.user
    is_authenticated = user.is_authenticated

    # 1. تجهيز بيانات الفاعل (actor)
    actor = user if is_authenticated else None
    actor_id = user.id if is_authenticated else None

    # 2. استخراج الـ IP 
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
    else:
        ip = request.META.get("REMOTE_ADDR")

    # 3. استخراج الـ User-Agent واقتطاعه ليناسب حد 255 حرفاً
    #  هنا يقولك انه اذا كان العميل اكبر من 255 حرف باتكون مشكلة لذلك ياخذ على مدى قاعدة البيانات فقط
    raw_user_agent = request.META.get("HTTP_USER_AGENT", "")
    user_agent = raw_user_agent[:255] if raw_user_agent else None

    try:
        # 4. تسجيل الخروج وحذف التوكنز
        logout(request)

        # 5. تسجيل الحدث في جدول audit_logs
        AuditLog.objects.create(
            actor_id=actor_id,
            action="LOGOUT",
            target_table="users",
            target_id=actor_id,
            old_values=None,
            new_values={"status": "logged_out"},
            ip_address=ip,
            user_agent=user_agent,
        )

        return True

    except Exception as error:
        # في حال حدوث أي خطأ، نسجله في ملفات السيرفر
        logger.error(
            f"Failed to logout user: actor_id={actor_id}, ip={ip}, error={str(error)}"
        )
        return False
