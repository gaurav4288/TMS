from django.contrib.auth import logout, authenticate, login
from django.contrib.auth.models import User
from django.contrib.auth.views import PasswordResetConfirmView, PasswordChangeView
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse_lazy
from django.shortcuts import render, redirect
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib import messages

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from internal_services.helper.config_utils import fetch_config_value

from .models import Profile
from .serializers import UserSerializer


# ---------- LOGIN ----------


def user_login(request):
    # If already logged in, redirect appropriately
    if request.user.is_authenticated:
        profile = getattr(request.user, "profile", None)
        if profile and profile.force_password_reset:
            # Mark that they came from login
            request.session["password_reset_from_login"] = True
            request.session["user_id_for_reset"] = request.user.id
            uid = urlsafe_base64_encode(force_bytes(request.user.pk))
            token = default_token_generator.make_token(request.user)
            return redirect("password_reset_confirm", uidb64=uid, token=token)
        return redirect("/frontend/")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        # 🔥 STEP 1: Check if username exists
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            messages.error(request, "Invalid username or password")
            return redirect("login")

        # 🔥 STEP 2: Check force_password_reset
        profile = getattr(user, "profile", None)

        if profile and profile.force_password_reset:
            # ✅ Skip password check, go directly to set-password
            messages.info(request, "Please set your password to continue.")
            request.session["password_reset_from_login"] = True
            request.session["user_id_for_reset"] = user.id
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            return redirect("password_reset_confirm", uidb64=uid, token=token)

        # 🔥 STEP 3: Normal flow - check password
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, "Logged in successfully.")
            return redirect("/frontend/")
        else:
            messages.error(request, "Invalid username or password")
            return redirect("login")

    return render(request, "registration/login.html")


# ---------- PROFILE APIs ----------


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def update_avatar(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    profile.avatar = request.FILES.get("avatar")
    profile.save()

    return Response(
        {"msg": "Avatar updated", "avatar": profile.avatar.url},
        status=status.HTTP_200_OK,
    )


@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def profile(request):
    user = request.user

    # 🔥 Check if password reset is required
    profile, _ = Profile.objects.get_or_create(user=user)
    if profile.force_password_reset:
        return Response(
            {"error": "Password reset required"}, status=status.HTTP_403_FORBIDDEN
        )

    if request.method == "GET":
        return Response(UserSerializer(user).data)

    if request.method == "PUT":
        data = request.data

        # User fields
        user.username = data.get("username", user.username)
        user.email = data.get("email", user.email)
        user.first_name = data.get("first_name", user.first_name)
        user.last_name = data.get("last_name", user.last_name)

        # Profile fields
        profile_data = data.get("profile", {})
        profile.bio = profile_data.get("bio", profile.bio)

        user.save()
        profile.save()

        return Response({"msg": "Profile updated"}, status=status.HTTP_200_OK)


# ---------- AUTH HELPERS ----------


@api_view(["GET"])
def check_auth(request):
    if not request.user.is_authenticated:
        return Response(
            {"is_authenticated": False}, status=status.HTTP_401_UNAUTHORIZED
        )

    profile = getattr(request.user, "profile", None)
    force_reset = profile.force_password_reset if profile else False

    return Response(
        {"is_authenticated": True, "force_password_reset": force_reset},
        status=status.HTTP_200_OK,
    )


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    # Clear the password reset session flags
    request.session.pop("password_reset_from_login", None)
    request.session.pop("user_id_for_reset", None)
    return redirect("login")  # ✅ Use URL name instead of path


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def check_auth_permission(request):
    """
    GET /api/check-auth-permission/?permissions=dashboard,tender-create

    OPTIONAL:
    GET /api/check-auth-permission/?permissions=a,b,c&mode=detailed
    """

    permissions_param = request.GET.get("permissions", "")
    mode = request.GET.get("mode", "simple")

    permission_list = [p.strip() for p in permissions_param.split(",") if p.strip()]

    if not permission_list:
        return Response(
            {"error": "permissions parameter required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    success, permission_config = fetch_config_value(
        config_name="account_config",
        field_name="permission",
    )

    if not success:
        return Response(
            {"error": permission_config}, status=status.HTTP_400_BAD_REQUEST
        )

    user_groups = set(request.user.groups.values_list("name", flat=True))

    # ---------- NEW DETAILED MODE ----------
    if mode == "detailed":

        result = {}

        for perm in permission_list:
            allowed_groups = set(permission_config.get(perm, []))
            result[perm] = bool(user_groups & allowed_groups)

        return Response(result)

    # ---------- OLD BEHAVIOR (KEEP SAME) ----------
    allowed = False

    for perm in permission_list:
        allowed_groups = set(permission_config.get(perm, []))

        if user_groups & allowed_groups:
            allowed = True
            break

    return Response({"allowed": allowed})


# ---------- PASSWORD FLOWS ----------


class SetPasswordView(PasswordResetConfirmView):
    template_name = "registration/set_password.html"  # ✅ Your custom template
    success_url = "/frontend/"  # ✅ Redirect to frontend after success
    post_reset_login = False

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        if not getattr(self, "validlink", False):
            return redirect("login")
        return response

    def form_valid(self, form):
        # Save the new password
        user = form.save()

        # Update profile
        profile, _ = Profile.objects.get_or_create(user=user)
        profile.force_password_reset = False
        profile.save()

        # Clear the session flags AFTER saving
        self.request.session.pop("password_reset_from_login", None)
        self.request.session.pop("user_id_for_reset", None)

        # Log the user in automatically after password reset
        login(self.request, user)
        messages.success(self.request, "Password set successfully. Welcome!")

        # ✅ Redirect to frontend
        return redirect("/frontend/")


class ChangePasswordView(PasswordChangeView):
    template_name = "registration/change_password.html"
    success_url = "/frontend/"  # ✅ Redirect to frontend after password change

    def form_valid(self, form):
        response = super().form_valid(form)

        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        profile.force_password_reset = False
        profile.save()

        messages.success(self.request, "Password changed successfully!")
        return response
