from django.urls import path

from . import views

urlpatterns = [
    path("csrf/", views.CsrfView.as_view(), name="auth-csrf"),
    path("login/", views.LoginView.as_view(), name="auth-login"),
    path("register/", views.RegisterView.as_view(), name="auth-register"),
    path("refresh/", views.RefreshView.as_view(), name="auth-refresh"),
    path("logout/", views.LogoutView.as_view(), name="auth-logout"),
    path("me/", views.MeView.as_view(), name="auth-me"),
    path(
        "email/verify/request/",
        views.RequestEmailVerificationView.as_view(),
        name="auth-email-verify-request",
    ),
    path(
        "email/verify/confirm/",
        views.ConfirmEmailVerificationView.as_view(),
        name="auth-email-verify-confirm",
    ),
    path(
        "password/reset/request/",
        views.PasswordResetRequestView.as_view(),
        name="auth-password-reset-request",
    ),
    path(
        "password/reset/confirm/",
        views.PasswordResetConfirmView.as_view(),
        name="auth-password-reset-confirm",
    ),
    path("password/change/", views.ChangePasswordView.as_view(), name="auth-password-change"),
    path("admin/users/", views.AdminUserListView.as_view(), name="auth-admin-users"),
]
