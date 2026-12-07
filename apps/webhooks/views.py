import hashlib
import hmac
import json
import logging
from django.conf import settings
from django.http import HttpResponse, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone

from apps.instagram.models import InstagramAccount
from apps.conversations.models import Conversation, Message

logger = logging.getLogger(__name__)


def verify_signature(request):
    signature_header = request.headers.get("X-Hub-Signature-256", "")
    if not signature_header.startswith("sha256="):
        return False

    expected_sig = signature_header[7:]
    app_secret = settings.META_APP_SECRET
    if not app_secret:
        logger.error("META_APP_SECRET not configured")
        return False

    computed = hmac.new(
        app_secret.encode("utf-8"),
        request.body,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected_sig, computed)


def handle_verification(request):
    mode = request.GET.get("hub.mode")
    token = request.GET.get("hub.verify_token")
    challenge = request.GET.get("hub.challenge")

    if mode == "subscribe" and token == settings.WEBHOOK_VERIFY_TOKEN:
        logger.info("Webhook verified")
        return HttpResponse(challenge, content_type="text/plain")

    logger.warning("Webhook verification failed")
    return HttpResponseForbidden("Verification failed")


def handle_event(request):
    if not verify_signature(request):
        logger.warning("Invalid webhook signature")
        return HttpResponseForbidden("Invalid signature")

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return HttpResponse("Bad JSON", status=400)

    if payload.get("object") != "instagram":
        return HttpResponse("Ignored", status=200)

    for entry in payload.get("entry", []):
        ig_user_id = entry.get("id")
        if not ig_user_id:
            continue

        account, _ = InstagramAccount.objects.get_or_create(
            ig_user_id=ig_user_id,
            defaults={"is_active": True}
        )

        for event in entry.get("messaging", []):
            process_messaging_event(account, event)

        for change in entry.get("changes", []):
            if change.get("field") == "comments":
                process_comment_event(account, change)

    return HttpResponse("EVENT_RECEIVED", status=200)

def process_messaging_event(account, event):
    message_data = event.get("message")
    if not message_data:
        return

    if message_data.get("is_echo"):
        return

    mid = message_data.get("mid")
    if not mid:
        return

    if Message.objects.filter(mid=mid).exists():
        logger.info("Duplicate message: %s", mid)
        return

    sender_id = event.get("sender", {}).get("id")
    if not sender_id or sender_id == account.ig_user_id:
        return

    timestamp = event.get("timestamp")
    if timestamp:
        sent_at = timezone.datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc)
    else:
        sent_at = timezone.now()

    conversation, _ = Conversation.objects.get_or_create(
        account=account,
        participant_igsid=sender_id,
        defaults={"last_message_at": sent_at},
    )

    Message.objects.create(
        conversation=conversation,
        mid=mid,
        direction="inbound",
        text=message_data.get("text", ""),
        raw_payload=event,
        sent_at=sent_at,
    )

    conversation.last_message_at = sent_at
    conversation.save(update_fields=["last_message_at"])

    logger.info("Stored inbound: sender=%s mid=%s", sender_id, mid)

    # Auto-reply (Phase 1: fixed text, no AI yet)
    _send_auto_reply(sender_id, conversation)

def _send_auto_reply(igsid, conversation):
    from apps.instagram.services import send_text_message
    from apps.chatbot.models import ChatbotSettings, KeywordTrigger

    settings_obj = ChatbotSettings.get_settings()
    if not settings_obj.is_enabled:
        logger.info("Chatbot disabled, skipping auto-reply for %s", igsid)
        return

    latest = conversation.messages.filter(direction="inbound").order_by("-sent_at").first()
    latest_text = latest.text if latest else ""

    trigger = KeywordTrigger.find_match(latest_text, "dm")
    if trigger:
        reply_text = trigger.response_text
        logger.info("Keyword '%s' matched for %s", trigger.keyword, igsid)
    else:
        reply_text = settings_obj.welcome_message or settings_obj.fallback_message

    if not reply_text:
        logger.warning("No reply text available, skipping")
        return

    try:
        result = send_text_message(igsid, reply_text)
    except RuntimeError as exc:
        logger.error("Auto-reply send failed for %s: %s", igsid, exc)
        return

    mid = result.get("message_id")
    if mid and not Message.objects.filter(mid=mid).exists():
        Message.objects.create(
            conversation=conversation,
            mid=mid,
            direction="outbound",
            text=reply_text,
            raw_payload=result,
            sent_at=timezone.now(),
        )
        logger.info("Replied to %s mid=%s", igsid, mid)
        
@csrf_exempt
def webhook_endpoint(request):
    if request.method == "GET":
        return handle_verification(request)
    elif request.method == "POST":
        return handle_event(request)
    return HttpResponseForbidden("Method not allowed")

def process_comment_event(account, change):
    """Handle a comment event (entry.changes[].value)."""
    value = change.get("value", {})
    comment_id = value.get("id")
    text = value.get("text", "")
    from_user = value.get("from", {})
    sender_id = from_user.get("id")
    if not comment_id or not sender_id:
        return

    from apps.chatbot.models import KeywordTrigger
    trigger = KeywordTrigger.find_match(text, "comment")
    if not trigger:
        logger.info("No keyword matched comment %s", comment_id)
        return

    from apps.instagram.services import reply_to_comment
    try:
        result = reply_to_comment(comment_id, trigger.response_text)
    except RuntimeError as exc:
        logger.error("Comment reply failed for %s: %s", comment_id, exc)
        return
    logger.info("Replied to comment %s with keyword '%s'", comment_id, trigger.keyword)