from django import forms
from .models import KeywordRule

class KeywordRuleForm(forms.ModelForm):
    class Meta:
        model = KeywordRule
        fields = ["keyword", "dm_message", "is_active"]
        widgets = {
            "keyword": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. link"}),
            "dm_message": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        }