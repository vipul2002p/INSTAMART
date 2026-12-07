from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages as django_messages
from django.utils import timezone

from apps.conversations.models import Conversation, Message
from apps.chatbot.models import ChatbotSettings
from apps.instagram.services import send_text_message
from apps.chatbot.forms import ChatbotSettingsForm


@login_required
def dashboard_home(request):
    conversations = Conversation.objects.select_related("account").order_by("-last_message_at")[:20]
    total_conversations = Conversation.objects.count()
    total_messages = Message.objects.count()
    inbound_count = Message.objects.filter(direction="inbound").count()
    outbound_count = Message.objects.filter(direction="outbound").count()
    chatbot_settings = ChatbotSettings.get_settings()

    context = {
        "conversations": conversations,
        "total_conversations": total_conversations,
        "total_messages": total_messages,
        "inbound_count": inbound_count,
        "outbound_count": outbound_count,
        "chatbot_settings": chatbot_settings,
    }
    return render(request, "dashboard/home.html", context)


@login_required
def conversation_detail(request, conversation_id):
    conversation = get_object_or_404(Conversation, id=conversation_id)
    messages = conversation.messages.order_by("sent_at")

    if request.method == "POST":
        text = request.POST.get("text", "").strip()
        if text:
            try:
                result = send_text_message(conversation.participant_igsid, text)
                mid = result.get("message_id")
                if mid and not Message.objects.filter(mid=mid).exists():
                    Message.objects.create(
                        conversation=conversation,
                        mid=mid,
                        direction="outbound",
                        text=text,
                        raw_payload=result,
                        sent_at=timezone.now(),
                    )
                    conversation.last_message_at = timezone.now()
                    conversation.save(update_fields=["last_message_at"])
                django_messages.success(request, "Message sent.")
            except RuntimeError as exc:
                django_messages.error(request, f"Send failed: {exc}")
        return redirect("dashboard:conversation_detail", conversation_id=conversation.id)

    return render(request, "dashboard/conversation_detail.html", {
        "conversation": conversation,
        "messages": messages,
    })


@login_required
def toggle_chatbot(request):
    settings_obj = ChatbotSettings.get_settings()
    if request.method == "POST":
        settings_obj.is_enabled = not settings_obj.is_enabled
        settings_obj.save(update_fields=["is_enabled", "updated_at"])
        state = "enabled" if settings_obj.is_enabled else "disabled"
        django_messages.success(request, f"Chatbot {state}.")
    return redirect("dashboard:home")

@login_required
def chatbot_settings(request):
    settings_obj = ChatbotSettings.get_settings()
    if request.method == "POST":
        form = ChatbotSettingsForm(request.POST, instance=settings_obj)
        if form.is_valid():
            form.save()
            django_messages.success(request, "Chatbot settings saved.")
            return redirect("dashboard:chatbot_settings")
    else:
        form = ChatbotSettingsForm(instance=settings_obj)

    return render(request, "dashboard/chatbot_settings.html", {
        "form": form,
        "settings_obj": settings_obj,
    })