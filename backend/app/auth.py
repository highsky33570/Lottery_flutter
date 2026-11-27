"""Cookie session auth for /admin (HTML login page, not browser Basic modal)."""

from __future__ import annotations

import secrets
from urllib.parse import quote

from fastapi import Request

from .config import settings

SESSION_USER_KEY = "admin_user"


class AdminLoginRequired(Exception):
    """Raised when an anonymous user hits a protected admin page."""

    def __init__(self, next_url: str = "/admin/") -> None:
        self.next_url = next_url


def is_logged_in(request: Request) -> bool:
    user = request.session.get(SESSION_USER_KEY)
    return bool(user) and secrets.compare_digest(str(user), settings.admin_username)


def login_user(request: Request) -> None:
    request.session[SESSION_USER_KEY] = settings.admin_username


def logout_user(request: Request) -> None:
    request.session.clear()


def require_admin(request: Request) -> str:
    """Protect admin HTML routes — redirect to login page when anonymous."""
    if is_logged_in(request):
        return settings.admin_username
    next_path = request.url.path
    if request.url.query:
        next_path = f"{next_path}?{request.url.query}"
    if not next_path.startswith("/admin") or next_path.startswith("/admin/login"):
        next_path = "/admin/"
    raise AdminLoginRequired(next_path)


def redirect_if_logged_in(request: Request, default: str = "/admin/"):
    from fastapi.responses import RedirectResponse

    if is_logged_in(request):
        return RedirectResponse(default, status_code=303)
    return None


def verify_credentials(username: str, password: str) -> bool:
    user_ok = secrets.compare_digest(username.strip(), settings.admin_username)
    pass_ok = secrets.compare_digest(password, settings.admin_password)
    return user_ok and pass_ok


def login_redirect_url(next_url: str) -> str:
    return f"/admin/login?next={quote(next_url or '/admin/', safe='')}"
