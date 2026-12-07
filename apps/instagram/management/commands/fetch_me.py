from django.core.management.base import BaseCommand, CommandError
from apps.instagram.services import get_me
from apps.instagram.models import InstagramAccount


class Command(BaseCommand):
    help = "Fetch Instagram account info via /me and upsert InstagramAccount."

    def handle(self, *args, **options):
        try:
            data = get_me()
        except RuntimeError as exc:
            raise CommandError(str(exc)) from exc

        ig_user_id = data.get("user_id") or data.get("id")
        username = data.get("username", "")
        account_type = data.get("account_type", "")

        if not ig_user_id:
            raise CommandError(f"/me response missing user_id/id: {data}")

        account, created = InstagramAccount.objects.update_or_create(
            ig_user_id=ig_user_id,
            defaults={
                "username": username,
                "account_type": account_type,
                "is_active": True,
            },
        )

        action = "Created" if created else "Updated"
        self.stdout.write(self.style.SUCCESS(
            f"{action} InstagramAccount: ig_user_id={ig_user_id} "
            f"username=@{username} type={account_type}"
        ))