from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("auth/instagram/", views.instagram_login, name="ig_login"),
    path("auth/instagram/callback/", views.instagram_callback, name="ig_callback"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("rules/<int:account_id>/", views.manage_rules, name="manage_rules"),
    path("rules/delete/<int:rule_id>/", views.delete_rule, name="delete_rule"),
    path("webhook/instagram/", views.instagram_webhook, name="ig_webhook"),
        path("privacy/policy", views.privacy_policy, name="privacy_policy"),
    path("terms/of/service", views.terms_of_Service, name="terms_of_Service"),
]

# https://7dbfp9sw-8080.inc1.devtunnels.ms/auth/instagram/callback
# https://7dbfp9sw-8080.inc1.devtunnels.ms/webhook/instagram/
