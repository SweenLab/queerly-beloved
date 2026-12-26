from rest_framework.permissions import BasePermission
from .services import account_ready


class ReadyAccount(BasePermission):
    message = "Authentication and a completed password change are required."

    def has_permission(self, request, view):
        return account_ready(request.user)
