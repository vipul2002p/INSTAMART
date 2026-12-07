from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.dashboard_home, name="home"),
    path("conversations/<int:conversation_id>/", views.conversation_detail, name="conversation_detail"),
    path("chatbot/settings/", views.chatbot_settings, name="chatbot_settings"),
    path("chatbot/toggle/", views.toggle_chatbot, name="toggle_chatbot"),
]