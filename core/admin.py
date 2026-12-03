from django.contrib import admin
from .models import InstagramAccount, KeywordRule

@admin.register(InstagramAccount)
class InstagramAccountAdmin(admin.ModelAdmin):
    list_display = ("username", "ig_user_id", "is_active", "token_expires_at", "created_at")
    list_filter = ("is_active",)
    search_fields = ("username", "ig_user_id")
    readonly_fields = ("ig_user_id", "created_at", "updated_at")

@admin.register(KeywordRule)
class KeywordRuleAdmin(admin.ModelAdmin):
    list_display = ("keyword", "account", "is_active", "created_at")
    list_filter = ("is_active", "account")
    search_fields = ("keyword", "dm_message")