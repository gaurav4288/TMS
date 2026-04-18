from django.db import models
from django.contrib.auth.models import User
from PIL import Image


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    avatar = models.ImageField(default="default.jpg", upload_to="profile_images")
    bio = models.TextField(blank=True)
    force_password_reset = models.BooleanField(default=True)

    def __str__(self):
        return self.user.username

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if self.avatar:
            img = Image.open(self.avatar.path)
            if img.height > 400 or img.width > 400:
                img.thumbnail((400, 400))
                img.save(self.avatar.path)

    @staticmethod
    def get_custom_model_name():
        return "user_profile"


class BulkUserUpload(models.Model):
    """
    Dummy model used only for admin UI.
    No database table will be created.
    """

    class Meta:
        managed = False
        verbose_name = "Bulk User Upload"
        verbose_name_plural = "Bulk User Upload"

    @staticmethod
    def get_custom_model_name():
        return "bulk_user_upload"
