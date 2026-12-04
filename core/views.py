import json
import requests
from datetime import timedelta
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.utils import timezone
from .models import InstagramAccount, KeywordRule
from .forms import KeywordRuleForm

def home(request):
    accounts = InstagramAccount.objects.filter(is_active=True)
    return render(request, "home.html", {"accounts": accounts})

def privacy_policy(request):
    return render(request, "privacy_policy.html")

def terms_of_Service(request):
    return render(request, "terms_of_service.html")

def instagram_login(request):
    scopes = "instagram_business_basic,instagram_business_manage_comments,instagram_business_manage_messages"
    redirect_uri = request.build_absolute_uri("/auth/instagram/callback/")
    auth_url = (
        f"https://www.instagram.com/oauth/authorize"
        f"?client_id={settings.INSTAGRAM_APP_ID}"
        f"&redirect_uri={redirect_uri}"
        f"&scope={scopes}"
        f"&response_type=code"
    )
    return redirect(auth_url)

def instagram_callback(request):
    code = request.GET.get("code")
    error = request.GET.get("error")

    if error or not code:
        messages.error(request, f"Login failed: {error or 'No code received'}")
        return redirect("home")

    # 1. Short-lived token
    token_url = "https://api.instagram.com/oauth/access_token"
    data = {
        "client_id": settings.INSTAGRAM_APP_ID,
        "client_secret": settings.INSTAGRAM_APP_SECRET,
        "grant_type": "authorization_code",
        "redirect_uri": request.build_absolute_uri("/auth/instagram/callback/"),
        "code": code,
    }
    resp = requests.post(token_url, data=data, timeout=15)
    short_data = resp.json()

    if "access_token" not in short_data:
        messages.error(request, f"Token exchange failed: {short_data}")
        return redirect("home")

    short_token = short_data["access_token"]

    # 2. Long-lived token
    long_resp = requests.get(
        "https://graph.instagram.com/access_token",
        params={
            "grant_type": "ig_exchange_token",
            "client_secret": settings.INSTAGRAM_APP_SECRET,
            "access_token": short_token,
        },
        timeout=15,
    )
    long_data = long_resp.json()
    long_token = long_data.get("access_token")
    expires_in = long_data.get("expires_in", 5184000)

    if not long_token:
        messages.error(request, f"Long-lived token failed: {long_data}")
        return redirect("home")

    # 3. Get account info
    me_resp = requests.get(
        "https://graph.instagram.com/v27.0/me",
        params={"fields": "user_id,username,account_type", "access_token": long_token},
        timeout=15,
    )
    me_data = me_resp.json()
    ig_id = me_data.get("user_id") or me_data.get("id")
    username = me_data.get("username", "unknown")

    if not ig_id:
        messages.error(request, f"Could not get Instagram user ID: {me_data}")
        return redirect("home")

    # Save account
    account, created = InstagramAccount.objects.update_or_create(
        ig_user_id=str(ig_id),
        defaults={
            "username": username,
            "access_token": long_token,
            "token_expires_at": timezone.now() + timedelta(seconds=int(expires_in)),
            "is_active": True,
        },
    )

    # Subscribe to comments webhook
    try:
        requests.post(
            f"https://graph.instagram.com/v27.0/{ig_id}/subscribed_apps",
            params={"subscribed_fields": "comments", "access_token": long_token},
            timeout=10,
        )
    except Exception:
        pass  # non-critical for first connection

    messages.success(request, f"Successfully connected @{username}")
    return redirect("dashboard")

def dashboard(request):
    accounts = InstagramAccount.objects.filter(is_active=True).prefetch_related("rules")
    return render(request, "dashboard.html", {"accounts": accounts})

def manage_rules(request, account_id):
    account = get_object_or_404(InstagramAccount, id=account_id, is_active=True)
    rules = account.rules.all()

    if request.method == "POST":
        form = KeywordRuleForm(request.POST)
        if form.is_valid():
            rule = form.save(commit=False)
            rule.account = account
            rule.save()
            messages.success(request, "Rule added successfully")
            return redirect("manage_rules", account_id=account.id)
    else:
        form = KeywordRuleForm()

    return render(request, "rules.html", {
        "account": account,
        "rules": rules,
        "form": form,
    })

def delete_rule(request, rule_id):
    rule = get_object_or_404(KeywordRule, id=rule_id)
    account_id = rule.account.id
    rule.delete()
    messages.success(request, "Rule deleted")
    return redirect("manage_rules", account_id=account_id)

@csrf_exempt
@require_http_methods(["GET", "POST"])
def instagram_webhook(request):
    if request.method == "GET":
        mode = request.GET.get("hub.mode")
        token = request.GET.get("hub.verify_token")
        challenge = request.GET.get("hub.challenge")

        if mode == "subscribe" and token == settings.WEBHOOK_VERIFY_TOKEN:
            return HttpResponse(challenge, content_type="text/plain")
        return HttpResponse("Verification failed", status=403)

    # POST - handle events
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except Exception:
        return HttpResponse("Bad payload", status=400)

    for entry in payload.get("entry", []):
        ig_id = str(entry.get("id", ""))
        for change in entry.get("changes", []):
            if change.get("field") != "comments":
                continue

            value = change.get("value", {})
            comment_id = value.get("id")
            text = (value.get("text") or "").lower().strip()

            if not comment_id or not text:
                continue

            try:
                account = InstagramAccount.objects.get(ig_user_id=ig_id, is_active=True)
            except InstagramAccount.DoesNotExist:
                continue

            for rule in account.rules.filter(is_active=True):
                if rule.keyword.lower() in text:
                    send_private_reply(account, comment_id, rule.dm_message)
                    break

    return HttpResponse("EVENT_RECEIVED", status=200)

def send_private_reply(account: InstagramAccount, comment_id: str, message_text: str):
    """Send one private reply using the comment_id"""
    url = f"https://graph.instagram.com/v27.0/{account.ig_user_id}/messages"
    headers = {
        "Authorization": f"Bearer {account.access_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "recipient": {"comment_id": comment_id},
        "message": {"text": message_text},
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=10)
        # Optional: log resp.status_code and resp.json()
        return resp
    except Exception as e:
        # Log the error in production
        print(f"Private reply failed: {e}")
        return None
