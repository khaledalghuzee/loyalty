from django.contrib import admin
from .models import Tier, User, UserProfile, AuthToken


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name = "الملف الشخصي ورصيد النقاط"
    readonly_fields = ("updated_at",)


@admin.register(Tier)
class TierAdmin(admin.ModelAdmin):
    list_display = ("name", "min_cards_required", "discount_percent", "transfer_fee_percent", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "email", "role", "status", "referral_code", "created_at", "last_login")
    list_filter = ("role", "status", "created_at")
    search_fields = ("username", "email", "referral_code")
    readonly_fields = ("created_at", "updated_at", "last_login")
    inlines = [UserProfileInline]
    fieldsets = (
        ("معلومات الحساب", {"fields": ("username", "email", "password")}),
        ("الأدوار والحالة", {"fields": ("role", "status", "email_verified_at")}),
        ("الإحالات", {"fields": ("referral_code", "referred_by")}),
        ("التواريخ", {"fields": ("last_login", "created_at", "updated_at")}),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "tier", "points_balance", "lifetime_points", "total_cards_used", "mac_address")
    list_filter = ("tier",)
    search_fields = ("user__username", "user__email", "full_name", "phone", "mac_address")
    readonly_fields = ("updated_at",)


@admin.register(AuthToken)
class AuthTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "purpose", "target_email", "attempts", "max_attempts", "expires_at", "used_at", "is_invalidated")
    list_filter = ("purpose", "is_invalidated", "created_at")
    search_fields = ("user__username", "target_email", "token_hash")
    readonly_fields = ("created_at",)