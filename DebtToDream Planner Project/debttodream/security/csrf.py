# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Synchroniser-token CSRF protection plus a same-origin check on every state-changing request."""
from __future__ import annotations

import secrets
from urllib.parse import urlparse

from fastapi import HTTPException, Request

UNSAFE = ("POST", "PUT", "PATCH", "DELETE")


def csrf_token(request: Request) -> str:
    token = request.session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf"] = token
    return token


def rotate_csrf(request: Request) -> None:
    request.session["csrf"] = secrets.token_urlsafe(32)


def _origin_ok(request: Request) -> bool:
    host = (request.headers.get("host") or "").lower()
    origin = request.headers.get("origin")
    if origin:
        return origin != "null" and urlparse(origin).netloc.lower() == host
    referer = request.headers.get("referer")
    if referer:
        return urlparse(referer).netloc.lower() == host
    return True


async def csrf_guard(request: Request) -> None:
    """App-wide dependency: every POST needs a valid token and a same-origin Origin/Referer."""
    if request.method not in UNSAFE:
        return
    if not _origin_ok(request):
        raise HTTPException(status_code=403, detail="Cross-origin request blocked.")
    submitted = request.headers.get("x-csrf-token")
    if not submitted and "form" in request.headers.get("content-type", ""):
        value = (await request.form()).get("csrf_token")
        submitted = value if isinstance(value, str) else None
    expected = request.session.get("csrf") or ""
    if not expected or not submitted or not secrets.compare_digest(str(expected), str(submitted)):
        raise HTTPException(status_code=403, detail="Security check failed. Reload the page and try again.")
