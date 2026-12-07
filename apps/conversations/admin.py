from django.contrib import admin
from .models import Conversation, Message

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("participant_igsid", "participant_username", "last_message_at", "is_active")

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("mid", "direction", "text", "sent_at")
    list_filter = ("direction",)