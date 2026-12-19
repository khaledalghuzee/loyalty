from django.contrib import admin
from .models import SystemSetting, AuditLog, NewsOffer


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = ("setting_key", "setting_value", "value_type", "is_public", "updated_by", "updated_at")
    list_filter = ("value_type", "is_public")
    search_fields = ("setting_key", "description", "setting_value")
    readonly_fields = ("updated_at",)

    def save_model(self, request, obj, form, change):
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "target_table", "target_id", "ip_address")
    list_filter = ("action", "target_table", "created_at")
    search_fields = ("actor__username", "action", "target_table", "target_id", "ip_address")
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    # سجل التدقيق للقراءة فقط حمايةً للنزاهة
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(NewsOffer)
class NewsOfferAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "is_published", "published_at", "expires_at", "created_by")
    list_filter = ("category", "is_published", "published_at")
    search_fields = ("title", "content")
    readonly_fields = ("created_at", "updated_at")

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)