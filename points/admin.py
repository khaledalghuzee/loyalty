from django.contrib import admin
from .models import PointTransaction, PointTransfer


@admin.register(PointTransaction)
class PointTransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "amount_display", "balance_after", "type", "reference_type", "reference_id", "created_at")
    list_filter = ("type", "created_at")
    search_fields = ("user__username", "user__email", "description", "reference_id")
    readonly_fields = [f.name for f in PointTransaction._meta.fields]

    def amount_display(self, obj):
        sign = "+" if obj.amount > 0 else ""
        color = "green" if obj.amount > 0 else "red"
        return f"{sign}{obj.amount}"
    amount_display.short_description = "المبلغ"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PointTransfer)
class PointTransferAdmin(admin.ModelAdmin):
    list_display = ("id", "sender", "receiver", "amount", "fee_points", "net_received", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("sender__username", "receiver__username", "notes")
    readonly_fields = ("sender", "receiver", "amount", "fee_points", "net_received", "created_at", "updated_at", "reversed_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False