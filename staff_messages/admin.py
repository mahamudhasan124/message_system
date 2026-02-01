from django.contrib import admin
from .models import Staff, OTP, Message, Reply, BossUpdate

@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ['name', 'mobile_number', 'is_verified', 'created_at']
    list_filter = ['is_verified', 'created_at']
    search_fields = ['name', 'mobile_number']

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['subject', 'staff', 'priority', 'status', 'created_at', 'is_shared_with_boss']
    list_filter = ['priority', 'status', 'is_shared_with_boss', 'created_at']
    search_fields = ['subject', 'content', 'staff__name']

@admin.register(Reply)
class ReplyAdmin(admin.ModelAdmin):
    list_display = ['message', 'is_from_director', 'created_at']  # Changed from is_from_admin
    list_filter = ['is_from_director', 'created_at']  # Changed from is_from_admin
    search_fields = ['content', 'message__subject']

@admin.register(OTP)
class OTPAdmin(admin.ModelAdmin):
    list_display = ['staff', 'otp_code', 'is_used', 'created_at']
    list_filter = ['is_used', 'created_at']
    search_fields = ['staff__name', 'staff__mobile_number']

@admin.register(BossUpdate)
class BossUpdateAdmin(admin.ModelAdmin):
    list_display = ['title', 'created_at', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['title', 'summary']
    filter_horizontal = ['included_messages']