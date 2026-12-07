import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def get_me():
    """
    Health check only. Under Unified Login, /me returns the System User,
    NOT the Instagram account. Do not rely on this for account resolution.
    """
    url = f"{settings.GRAPH_API_BASE_URL}/me"
    params = {"access_token": settings.META_ACCESS_TOKEN}
    resp = requests.get(url, params=params, timeout=15)
    if resp.status_code != 200:
        raise RuntimeError(f"/me failed: {resp.status_code} {resp.text[:300]}")
    return resp.json()


def send_text_message(igsid, text):
    """
    Send a text message via Unified Login.
    Uses the Instagram account ID directly in the path (NOT /me).
    """
    if not text or len(text.encode("utf-8")) > 1000:
        raise RuntimeError("Message text must be 1-1000 UTF-8 bytes")

    ig_id = settings.INSTAGRAM_ACCOUNT_ID
    if not ig_id:
        raise RuntimeError("INSTAGRAM_ACCOUNT_ID not configured in .env")

    url = f"{settings.GRAPH_API_BASE_URL}/{ig_id}/messages"
    payload = {
        "recipient": {"id": igsid},
        "message": {"text": text},
    }
    headers = {
        "Authorization": f"Bearer {settings.META_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }

    resp = requests.post(url, json=payload, headers=headers, timeout=15)
    if resp.status_code != 200:
        raise RuntimeError(f"Send failed: {resp.status_code} {resp.text[:300]}")

    data = resp.json()
    logger.info("Sent message to igsid=%s mid=%s", igsid, data.get("message_id"))
    return data

def reply_to_comment(comment_id, text):
    """
    Reply publicly to an Instagram comment.
    Uses POST /<comment_id>/replies with the account access token.
    """
    if not text or len(text.encode("utf-8")) > 2200:
        raise RuntimeError("Comment reply must be 1-2200 UTF-8 bytes")

    url = f"{settings.GRAPH_API_BASE_URL}/{comment_id}/replies"
    payload = {"message": text}
    headers = {
        "Authorization": f"Bearer {settings.META_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
    except requests.RequestException as exc:
        raise RuntimeError(f"Network error replying to comment: {exc}") from exc
    if resp.status_code != 200:
        raise RuntimeError(
            f"Comment reply failed: {resp.status_code} {resp.text[:300]}"
        )
    return resp.json()