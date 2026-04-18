from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.db import transaction
from django.conf import settings

from internal_services.notifications import notify
from accounts.models import Profile


def _normalize_user_data(data: dict) -> dict:
    """
    Ensures email exists and username is generated if missing.
    """
    email = data.get("email")
    if not email:
        raise ValueError("Email is required")

    username = data.get("username")
    if not username:
        username = email.split("@")[0]

    return {
        "username": username.strip(),
        "email": email.strip().lower(),
        "first_name": data.get("first_name", "").strip(),
        "last_name": data.get("last_name", "").strip(),
    }


def _send_set_password_notification(user: User, request):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)

    set_password_url = (
        f"{request.scheme}://{request.get_host()}" f"/auth/set-password/{uid}/{token}/"
    )

    email_body = f"""
    <p>Hello <b>{user.username}</b>,</p>
    <p>Your account has been created.</p>
    <p>
        <a href="{set_password_url}">
            Click here to set your password
        </a>
    </p>
    <p>If you did not expect this, please ignore this email.</p>
    """

    notify(
        subject="Account Created",
        description="Account created. Password setup required.",
        category="ACCOUNT",
        users=[user],
        should_send_email=True,
        email_subject="Set your password",
        email_body=email_body,
    )


@transaction.atomic
def create_users_bulk_from_admin(users: list[dict], request) -> int:
    created_count = 0

    for raw_data in users:
        try:
            data = _normalize_user_data(raw_data)

            if User.objects.filter(email=data["email"]).exists():
                continue

            if User.objects.filter(username=data["username"]).exists():
                continue

            user = User(
                username=data["username"],
                email=data["email"],
                first_name=data["first_name"],
                last_name=data["last_name"],
                is_active=True,
            )
            user.set_unusable_password()
            user.save()

            # Profile is auto-created by signal
            profile = user.profile
            profile.force_password_reset = True
            profile.save()

            _send_set_password_notification(user, request)

            created_count += 1

        except Exception as e:
            # You may log this later
            continue

    return created_count
