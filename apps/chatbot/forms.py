from django import forms
from .models import ChatbotSettings


class ChatbotSettingsForm(forms.ModelForm):
    class Meta:
        model = ChatbotSettings
        fields = [
            "is_enabled",
            "welcome_message",
            "fallback_message",
            "custom_instructions",
            "business_name",
            "response_language",
        ]
        widgets = {
            "welcome_message": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
            "fallback_message": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
            "custom_instructions": forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
            "business_name": forms.TextInput(attrs={"class": "form-control"}),
            "response_language": forms.TextInput(attrs={"class": "form-control"}),
            "is_enabled": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }