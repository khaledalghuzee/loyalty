import base64
import hashlib
from django.conf import settings

try:
    from cryptography.fernet import Fernet
except ImportError:
    Fernet = None


def _get_cipher_suite():
    if Fernet is None:
        raise ImportError(
            "يرجى التأكد من تثبيت مكتبة cryptography عبر الأمر: pip install cryptography"
        )
    # توليد مفتاح 32-byte متماثل ومشتق بأمان من Django SECRET_KEY
    derived_key = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
    fernet_key = base64.urlsafe_b64encode(derived_key)
    return Fernet(fernet_key)


def encrypt_password(raw_password: str) -> str:
    """تشفير كلمة مرور الراوتر قبل تخزينها."""
    if not raw_password:
        return ""
    cipher = _get_cipher_suite()
    return cipher.encrypt(raw_password.encode("utf-8")).decode("utf-8")


def decrypt_password(encrypted_token: str) -> str:
    """فك تشفير كلمة مرور الراوتر لاستخدامها في الاتصال."""
    if not encrypted_token:
        return ""
    cipher = _get_cipher_suite()
    return cipher.decrypt(encrypted_token.encode("utf-8")).decode("utf-8")