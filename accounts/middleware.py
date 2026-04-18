from django.shortcuts import redirect
from django.contrib.auth import logout
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes


class ForcePasswordResetMiddleware:
    """
    Middleware to enforce password reset flow for users with force_password_reset=True

    Flow:
    1. Anonymous users: Only access to login page
    2. Authenticated users with force_password_reset=True: Must set password first
    3. Normal authenticated users: Full access
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        user = request.user

        # ✅ STEP 1: Allow these paths for everyone (bypass all checks)
        allowed_paths = [
            "/auth/logout_view/",
            "/admin/",
            "/static/",
            "/media/",
            "/api/",
        ]

        if any(path.startswith(p) for p in allowed_paths):
            return self.get_response(request)

        # ✅ STEP 2: Handle anonymous (not logged in) users
        if not user.is_authenticated:
            if path.startswith("/auth/login/"):
                return self.get_response(request)

            if path.startswith("/auth/set-password/"):
                return self.get_response(request)

            return redirect("login")


        # ✅ STEP 3: User is authenticated - get profile
        profile = getattr(user, "profile", None)
        needs_password_reset = profile and profile.force_password_reset

        # ✅ STEP 4: Authenticated user trying to access login page
        if path.startswith("/auth/login/"):
            if needs_password_reset:
                # Send to set-password with session flag
                return self._redirect_to_set_password(request, user)
            # Normal user - send to frontend
            return redirect("/frontend/")

        # ✅ STEP 5: Allow set-password page
        if path.startswith("/auth/set-password/"):
            return self.get_response(request)

        # ✅ STEP 6: User needs password reset but trying to access other pages
        if needs_password_reset:
            # Logout and redirect to login (which will redirect to set-password)
            logout(request)
            return redirect("login")

        # ✅ STEP 7: Normal authenticated user - allow access
        return self.get_response(request)

    def _redirect_to_set_password(self, request, user):
        """
        Helper method to redirect user to set-password page with proper session flags
        """
        request.session["password_reset_from_login"] = True
        request.session["user_id_for_reset"] = user.id
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        return redirect("password_reset_confirm", uidb64=uid, token=token)
