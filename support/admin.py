from django.contrib import admin
from .models import Ticket, TicketReply, Notification


class TicketReplyInline(admin.TabularInline):
    model = TicketReply
    extra = 1
    fields = ("sender", "message", "attachment_url", "is_internal_note", "created_at")
    readonly_fields = ("created_at",)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "subject", "user", "type", "priority", "status", "assigned_to", "created_at", "resolved_at")
    list_filter = ("status", "priority", "type", "created_at")
    search_fields = ("subject", "description", "user__username", "user__phone")
    readonly_fields = ("created_at", "updated_at")
    inlines = [TicketReplyInline]
    fieldsets = (
        ("بيانات التذكرة", {
            "fields": ("user", "type", "priority", "subject", "description", "location_ap", "attachment_url")
        }),
        ("المعالجة والإسناد", {
            "fields": ("status", "assigned_to", "resolved_at")
        }),
        ("التواريخ", {
            "fields": ("created_at", "updated_at")
        }),
    )


@admin.register(TicketReply)
class TicketReplyAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "sender", "is_internal_note", "created_at")
    list_filter = ("is_internal_note", "created_at")
    search_fields = ("message", "ticket__subject", "sender__username")
    readonly_fields = ("created_at",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "type", "is_read", "read_at", "created_at")
    list_filter = ("is_read", "type", "created_at")
    search_fields = ("title", "message", "user__username")
    readonly_fields = ("created_at",)