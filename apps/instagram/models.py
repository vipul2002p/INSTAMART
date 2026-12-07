from django.db import models


class InstagramAccount(models.Model):
    """Represents the Instagram Professional account connected to this app."""
    ig_user_id = models.CharField(
        max_length=64,
        unique=True,
        help_text="Instagram professional account ID (from webhook entry.id)"
    )
    username = models.CharField(max_length=255, blank=True, default="")
    account_type = models.CharField(max_length=32, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Instagram Account"
        verbose_name_plural = "Instagram Accounts"

    def __str__(self):
        return f"@{self.username}" if self.username else self.ig_user_id