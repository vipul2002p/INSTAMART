from django.contrib import admin
from .models import InstagramAccount

@admin.register(InstagramAccount)
class InstagramAccountAdmin(admin.ModelAdmin):
    list_display = ("ig_user_id", "username", "account_type", "is_active", "created_at")