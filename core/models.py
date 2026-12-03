from django.db import models
from django.utils import timezone

class InstagramAccount(models.Model):
    ig_user_id = models.CharField(max_length=100, unique=True)
    username = models.CharField(max_length=150)
    access_token = models.TextField()
    token_expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.username} ({self.ig_user_id})"

    @property
    def is_token_valid(self):
        if not self.token_expires_at:
            return True
        return self.token_expires_at > timezone.now()

class KeywordRule(models.Model):
    account = models.ForeignKey(InstagramAccount, on_delete=models.CASCADE, related_name="rules")
    keyword = models.CharField(max_length=100, help_text="Case-insensitive match (e.g. link, price, info)")
    dm_message = models.TextField(help_text="The private reply that will be sent")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("account", "keyword")

    def __str__(self):
        return f"{self.keyword} → {self.account.username}"