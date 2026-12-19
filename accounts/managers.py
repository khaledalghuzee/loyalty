import secrets
import string
from django.contrib.auth.base_user import BaseUserManager


class UserManager(BaseUserManager):
    """مدير مخصص لنموذج المستخدمين يتماشى مع البنية المخصصة للنظام."""

    @staticmethod
    def generate_referral_code(length=8) -> str:
        """توليد كود إحالة عشوائي فريد مكون من حروف كبيرة وأرقام."""
        chars = string.ascii_uppercase + string.digits
        return "".join(secrets.choice(chars) for _ in range(length))

    def create_user(self, username, email, password=None, **extra_fields):
        if not username:
            raise ValueError("يجب تحديد اسم المستخدم (username).")
        if not email:
            raise ValueError("يجب تحديد البريد الإلكتروني (email).")

        email = self.normalize_email(email).lower()
        username = username.strip().lower()

        if "referral_code" not in extra_fields or not extra_fields["referral_code"]:
            extra_fields["referral_code"] = self.generate_referral_code()
        else:
            extra_fields["referral_code"] = extra_fields["referral_code"].upper()

        user = self.model(username=username, email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_superuser(self, username, email, password=None, **extra_fields):
        extra_fields.setdefault("role", self.model.Role.ADMIN)
        extra_fields.setdefault("status", self.model.Status.ACTIVE)

        if extra_fields.get("role") != self.model.Role.ADMIN:
            raise ValueError("المسؤول الأساسي يجب أن يمتلك role='admin'.")

        return self.create_user(username, email, password, **extra_fields)