from django.contrib import admin
from .models import ChatbotSettings

@admin.register(ChatbotSettings)
class ChatbotSettingsAdmin(admin.ModelAdmin):
    list_display = ("is_enabled", "business_name", "response_language", "updated_at")

from .models import ChatbotSettings, KeywordTrigger

@admin.register(KeywordTrigger)
class KeywordTriggerAdmin(admin.ModelAdmin):
    list_display = ("keyword", "scope", "match_type", "is_active", "updated_at")
    list_filter = ("scope", "match_type", "is_active")
    search_fields = ("keyword", "response_text")