from django.db import models


class ChatbotSettings(models.Model):
    """Singleton-style settings for the chatbot (Phase 1: single account)."""
    is_enabled = models.BooleanField(default=True)
    welcome_message = models.TextField(
        blank=True,
        default="Thanks for reaching out! How can we help you today?"
    )
    fallback_message = models.TextField(
        blank=True,
        default="Sorry, I didn't quite understand that. A team member will follow up shortly."
    )
    custom_instructions = models.TextField(
        blank=True,
        default="",
        help_text="Instructions for the AI when generating replies. Leave empty for Phase 1."
    )
    business_name = models.CharField(max_length=255, blank=True, default="")
    response_language = models.CharField(max_length=10, blank=True, default="en")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Chatbot Settings"
        verbose_name_plural = "Chatbot Settings"

    def __str__(self):
        return f"Chatbot {'ON' if self.is_enabled else 'OFF'}"

    @classmethod
    def get_settings(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class KeywordTrigger(models.Model):
    """Maps a keyword to a canned response, for DMs and/or comments."""
    SCOPE_CHOICES = [
        ("dm", "DMs only"),
        ("comment", "Comments only"),
        ("both", "DMs and comments"),
    ]
    MATCH_CHOICES = [
        ("exact", "Exact match (case-insensitive)"),
        ("contains", "Contains keyword"),
    ]

    keyword = models.CharField(max_length=100, db_index=True)
    response_text = models.TextField()
    scope = models.CharField(max_length=10, choices=SCOPE_CHOICES, default="dm")
    match_type = models.CharField(max_length=10, choices=MATCH_CHOICES, default="contains")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["keyword"]
        verbose_name = "Keyword Trigger"
        verbose_name_plural = "Keyword Triggers"

    def __str__(self):
        return f"{self.keyword} -> {self.response_text[:40]}"

    @classmethod
    def find_match(cls, text, scope):
        """Return the first active trigger matching text for the given scope."""
        if not text:
            return None
        text_lower = text.lower().strip()
        candidates = cls.objects.filter(
            is_active=True,
            scope__in=[scope, "both"],
        ).order_by("id")
        for trigger in candidates:
            kw = trigger.keyword.lower().strip()
            if not kw:
                continue
            if trigger.match_type == "exact" and text_lower == kw:
                return trigger
            if trigger.match_type == "contains" and kw in text_lower:
                return trigger
        return None