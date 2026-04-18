from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.signals import user_logged_in
from django.contrib.auth.models import User
from .models import Profile


@receiver(post_save, sender=User)
def ensure_profile_exists(sender, instance, created, **kwargs):
    """
    Automatically create profile when user is created.
    Safe against duplicates.
    """
    Profile.objects.get_or_create(
        user=instance, defaults={"force_password_reset": not instance.is_superuser}
    )


@receiver(user_logged_in)
def ensure_profile_on_login(sender, user, request, **kwargs):
    """
    Extra safety: ensure profile exists even if missing.
    """
    Profile.objects.get_or_create(user=user)
