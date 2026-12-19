from django.contrib import admin
from .models import Reward, Referral, UserReward, Discount


@admin.register(Reward)
class RewardAdmin(admin.ModelAdmin):
    list_display = ("title", "reward_type", "condition_type", "condition_value", "reward_value", "reward_package", "is_repeatable", "is_active")
    list_filter = ("reward_type", "condition_type", "is_active", "is_repeatable")
    search_fields = ("title", "description")


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ("referrer", "referred_user", "reward_points", "status", "created_at", "completed_at")
    list_filter = ("status", "created_at")
    search_fields = ("referrer__username", "referred_user__username")
    readonly_fields = ("created_at", "completed_at")


@admin.register(UserReward)
class UserRewardAdmin(admin.ModelAdmin):
    list_display = ("user", "reward", "status", "milestone_achieved", "granted_by_admin", "expires_at", "redeemed_at", "granted_at")
    list_filter = ("status", "reward__reward_type", "granted_at")
    search_fields = ("user__username", "reward__title", "notes")
    readonly_fields = ("granted_at",)


@admin.register(Discount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = ("title", "discount_percent", "package", "min_tier", "is_stackable", "starts_at", "ends_at", "is_active")
    list_filter = ("is_active", "is_stackable", "min_tier", "starts_at")
    search_fields = ("title", "package__name")