from django.db import models
from apps.instagram.models import InstagramAccount


class Conversation(models.Model):
    """A DM thread between an Instagram user and our connected account."""
    account = models.ForeignKey(
        InstagramAccount,
        on_delete=models.CASCADE,
        related_name="conversations"
    )
    participant_igsid = models.CharField(
        max_length=64,
        db_index=True,
        help_text="Instagram-scoped ID of the other person in the conversation"
    )
    participant_username = models.CharField(max_length=255, blank=True, default="")
    last_message_at = models.DateTimeField(null=True, blank=True, db_index=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("account", "participant_igsid")
        ordering = ["-last_message_at"]

    def __str__(self):
        return f"{self.participant_username or self.participant_igsid}"


class Message(models.Model):
    """A single DM message, incoming or outgoing."""
    DIRECTION_CHOICES = [
        ("inbound", "Inbound"),
        ("outbound", "Outbound"),
    ]

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages"
    )
    mid = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Instagram message ID from webhook (message.mid)"
    )
    direction = models.CharField(max_length=16, choices=DIRECTION_CHOICES)
    text = models.TextField(blank=True, default="")
    raw_payload = models.JSONField(default=dict, blank=True)
    sent_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sent_at"]

    def __str__(self):
        return f"{self.direction}: {self.text[:50]}"