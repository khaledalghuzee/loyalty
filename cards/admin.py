from django.contrib import admin
from .models import Package, SystemCard, CardPurchase, ExternalCardClaim


@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):
    list_display = ("name", "points_cost", "duration_hours", "data_limit_mb", "mikrotik_profile", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("name", "mikrotik_profile")
    ordering = ("points_cost",)


@admin.register(SystemCard)
class SystemCardAdmin(admin.ModelAdmin):
    list_display = ("card_code", "package", "status", "expires_at", "created_at")
    list_filter = ("status", "package", "created_at")
    search_fields = ("card_code", "card_password")
    readonly_fields = ("created_at", "updated_at")


@admin.register(CardPurchase)
class CardPurchaseAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "package", "system_card", "original_points_cost", "discount_percent", "points_paid", "is_free_reward", "purchased_at")
    list_filter = ("is_free_reward", "purchased_at", "package")
    search_fields = ("user__username", "user__email", "system_card__card_code")
    readonly_fields = ("purchased_at",)

    def has_add_permission(self, request):
        # منع إضافة عمليات شراء يدوية من لوحة التحكم، يجب أن تتم عبر السيرفس المنطقية
        return False


@admin.register(ExternalCardClaim)
class ExternalCardClaimAdmin(admin.ModelAdmin):
    list_display = ("card_code", "user", "mikrotik_profile", "points_earned", "verified_via", "claimed_at")
    list_filter = ("verified_via", "claimed_at")
    search_fields = ("card_code", "user__username", "mikrotik_profile")
    readonly_fields = ("claimed_at",)