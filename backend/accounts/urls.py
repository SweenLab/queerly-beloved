from django.urls import path
from . import views

urlpatterns = [
    path("csrf/", views.csrf),
    path("setup/", views.initial_setup),
    path("login/", views.sign_in),
    path("logout/", views.sign_out),
    path("me/", views.me),
    path("change-password/", views.change_password),
    path("admin/accounts/", views.create_account),
    path("admin/account-list/", views.list_accounts),
    path("admin/accounts/<int:user_id>/status/", views.account_status),
    path("admin/accounts/<int:user_id>/delete/", views.delete_account),
    path("admin/accounts/<int:user_id>/reset-password/", views.reset_account),
]
