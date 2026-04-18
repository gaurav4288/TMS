from django.urls import path
from . import views

urlpatterns = [
    path("profile/", views.profile, name="profile"),
    path("profile/avatar/", views.update_avatar, name="update_avatar"),
    path("check-auth/", views.check_auth, name="check_auth"),
    path("login/", views.user_login, name="login"),
    path("logout_view/", views.logout_view, name="logout_view"),
    path(
        "check-auth-permission/",
        views.check_auth_permission,
        name="check_auth_permission",
    ),
    path(
        "set-password/<uidb64>/<token>/",
        views.SetPasswordView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "change-password/", views.ChangePasswordView.as_view(), name="password_change"
    ),
]
