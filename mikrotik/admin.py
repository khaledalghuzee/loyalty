from django import forms
from django.contrib import admin
from .models import MikrotikRouter, MikrotikCardProfile


class MikrotikCardProfileInline(admin.TabularInline):
    model = MikrotikCardProfile
    extra = 0
    fields = ("profile_name", "points_reward", "price_money", "is_active", "last_synced_at")
    readonly_fields = ("last_synced_at",)


class MikrotikRouterAdminForm(forms.ModelForm):
    password_input = forms.CharField(
        label="كلمة مرور الـ API",
        widget=forms.PasswordInput(render_value=False),
        required=False,
        help_text="اترك الحقل فارغاً إذا كنت لا ترغب بتغيير كلمة المرور الحالية."
    )

    class Meta:
        model = MikrotikRouter
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields["password_input"].required = True

    def save(self, commit=True):
        instance = super().save(commit=False)
        pwd = self.cleaned_data.get("password_input")
        if pwd:
            instance.set_plain_password(pwd)
        if commit:
            instance.save()
        return instance


@admin.register(MikrotikRouter)
class MikrotikRouterAdmin(admin.ModelAdmin):
    form = MikrotikRouterAdminForm
    list_display = (
        "name", "host", "api_port", "api_protocol", "ros_major_version", 
        "is_default", "is_active", "last_connected_at"
    )
    list_filter = ("api_protocol", "ros_major_version", "is_default", "is_active")
    search_fields = ("name", "host", "username")
    readonly_fields = ("last_connected_at", "last_error", "created_at", "updated_at", "encrypted_password")
    inlines = [MikrotikCardProfileInline]

    fieldsets = (
        ("المعلومات الأساسية", {
            "fields": ("name", "host", "is_default", "is_active")
        }),
        ("إعدادات الاتصال والمنفذ", {
            "fields": ("api_protocol", "api_port", "ros_major_version", "routeros_version", "use_legacy_login", "verify_ssl", "timeout_seconds")
        }),
        ("بيانات المصادقة", {
            "fields": ("username", "password_input", "hotspot_server")
        }),
        ("الحالة والتشخيص", {
            "fields": ("last_connected_at", "last_error", "updated_by", "created_at", "updated_at")
        }),
    )

    def save_model(self, request, obj, form, change):
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(MikrotikCardProfile)
class MikrotikCardProfileAdmin(admin.ModelAdmin):
    list_display = ("profile_name", "router", "points_reward", "price_money", "is_active", "last_synced_at")
    list_filter = ("is_active", "router")
    search_fields = ("profile_name", "description")
    readonly_fields = ("last_synced_at", "created_at", "updated_at")