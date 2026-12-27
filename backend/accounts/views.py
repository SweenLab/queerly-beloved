import json

from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .models import AccountState
from .services import (
    account_ready, clear_username_attempts, normalize_username,
    provision_user, reserve_login_attempt, reset_user_password,
    create_first_admin, setup_required, valid_setup_code, SetupClosed,
)


def payload(request):
    try:
        if request.content_type != "application/json" or len(request.body) > 16384:
            return None
        data = json.loads(request.body)
        return data if isinstance(data, dict) else None
    except (ValueError, UnicodeDecodeError):
        return None


def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def identity(user):
    state = AccountState.objects.filter(user=user).first()
    return {
        "id": user.pk, "username": user.username,
        "is_admin": user.is_superuser,
        "must_change_password": state is None or state.must_change_password,
    }


def admin_allowed(request):
    return account_ready(request.user) and request.user.is_superuser


@never_cache
@require_GET
def csrf(request):
    return JsonResponse({"csrf_token": get_token(request)})


@never_cache
@csrf_protect
@require_http_methods(["GET", "POST"])
def initial_setup(request):
    if request.method == "GET":
        return JsonResponse({"setup_required": setup_required()})
    if not setup_required():
        return error("Initial setup is already complete. Refresh to sign in.", 409)
    body = payload(request)
    if body is None:
        return error("Invalid JSON request.")
    if not valid_setup_code(body.get("setup_code")):
        return error("Invalid setup code. Check your application container logs.", 403)
    password = body.get("password")
    if not isinstance(password, str) or password != body.get("confirm_password"):
        return error("Passwords do not match.")
    try:
        user = create_first_admin(body.get("username"), password)
    except SetupClosed as exc:
        return error(str(exc), 409)
    except ValueError as exc:
        return error(str(exc))
    except ValidationError as exc:
        return JsonResponse({"error": "Password validation failed.", "details": exc.messages}, status=400)
    login(request, user)
    return JsonResponse(identity(user), status=201)


@never_cache
@csrf_protect
@require_POST
def sign_in(request):
    body = payload(request)
    if body is None:
        return error("Invalid JSON request.")
    try:
        username = normalize_username(body.get("username"))
    except ValueError:
        return error("Invalid username or password.", 401)
    password = body.get("password")
    if not isinstance(password, str) or len(password) > 1024:
        return error("Invalid username or password.", 401)
    # Do not trust client-supplied forwarding headers.
    addr = request.META.get("REMOTE_ADDR", "unknown")
    if not reserve_login_attempt(username, addr):
        return error("Too many attempts. Try again later.", 429)
    user = authenticate(request, username=username, password=password)
    if user is None or not AccountState.objects.filter(user=user).exists():
        return error("Invalid username or password.", 401)
    clear_username_attempts(username)
    login(request, user)
    return JsonResponse(identity(user))


@never_cache
@require_GET
def me(request):
    if not request.user.is_authenticated:
        return error("Authentication required.", 401)
    return JsonResponse(identity(request.user))


@never_cache
@csrf_protect
@require_POST
def sign_out(request):
    logout(request)
    return JsonResponse({"ok": True})


@never_cache
@csrf_protect
@require_POST
@transaction.atomic
def change_password(request):
    if not request.user.is_authenticated:
        return error("Authentication required.", 401)
    body = payload(request)
    if body is None:
        return error("Invalid JSON request.")
    current = body.get("current_password")
    new = body.get("new_password")
    if not all(isinstance(p, str) and 0 < len(p) <= 1024 for p in (current, new)):
        return error("Provide the current and new passwords.")
    user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
    if not user.check_password(current):
        return error("Current password is incorrect.", 400)
    if current == new:
        return error("Choose a different password.")
    try:
        validate_password(new, user=user)
    except ValidationError as exc:
        return JsonResponse({"error": "Password validation failed.", "details": exc.messages}, status=400)
    user.set_password(new)
    user.save(update_fields=["password"])
    AccountState.objects.update_or_create(
        user=user, defaults={"must_change_password": False, "password_changed_at": timezone.now()},
    )
    update_session_auth_hash(request, user)
    return JsonResponse(identity(user))


@never_cache
@csrf_protect
@require_POST
def create_account(request):
    if not admin_allowed(request):
        return error("Administrator access required.", 403)
    body = payload(request)
    if body is None:
        return error("Invalid JSON request.")
    try:
        user, password = provision_user(body.get("username"))
    except ValueError as exc:
        return error(str(exc))
    except IntegrityError:
        return error("That username already exists.", 409)
    # This one response is the only plaintext copy provided to an administrator.
    return JsonResponse({**identity(user), "temporary_password": password}, status=201)


@never_cache
@csrf_protect
@require_POST
def reset_account(request, user_id):
    if not admin_allowed(request):
        return error("Administrator access required.", 403)
    user = get_user_model().objects.filter(pk=user_id).first()
    if user is None:
        return error("Account not found.", 404)
    try:
        password = reset_user_password(user)
    except ValueError as exc:
        return error(str(exc))
    return JsonResponse({"id": user.pk, "username": user.username,
                         "must_change_password": True, "temporary_password": password})

@never_cache
@require_GET
def list_accounts(request):
    if not admin_allowed(request):
        return error("Administrator access required.", 403)
    return JsonResponse([{
        **identity(u), "active": u.is_active,
    } for u in get_user_model().objects.order_by("username")], safe=False)


@never_cache
@csrf_protect
@require_POST
@transaction.atomic
def account_status(request, user_id):
    if not admin_allowed(request):
        return error("Administrator access required.", 403)
    user = get_user_model().objects.select_for_update().filter(pk=user_id).first()
    if user is None: return error("Account not found.", 404)
    if user.is_superuser: return error("Cannot deactivate an administrator.", 400)
    body = payload(request)
    if body is None or not isinstance(body.get("active"), bool): return error("Specify active status.")
    user.is_active=body["active"]
    user.set_unusable_password()
    user.save(update_fields=["is_active","password"])
    AccountState.objects.update_or_create(user=user,defaults={"must_change_password":True,"password_changed_at":None})
    if user.is_active:
        password=reset_user_password(user)
        return JsonResponse({**identity(user),"active":True,"temporary_password":password})
    return JsonResponse({**identity(user),"active":False})


@never_cache
@csrf_protect
@require_POST
@transaction.atomic
def delete_account(request,user_id):
    if not admin_allowed(request): return error("Administrator access required.",403)
    user=get_user_model().objects.filter(pk=user_id).first()
    if user is None: return error("Account not found.",404)
    if user.is_superuser: return error("Cannot delete an administrator.",400)
    from planning.models import Membership, PlanningItem
    if Membership.objects.filter(user=user,role="owner").exists() or PlanningItem.objects.filter(created_by=user).exists():
        return error("Account owns a wedding or created records. Deactivate it instead.",409)
    user.delete()
    return JsonResponse({"ok":True})
