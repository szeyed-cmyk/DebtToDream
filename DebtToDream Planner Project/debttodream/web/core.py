# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Shared web helpers: templates, auth dependencies, flash messages, rendering."""
from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import APP_NAME, DEVELOPER, SHORT_NAME, __version__
from ..config import get_settings
from ..db import get_db
from ..models import User
from ..security.csrf import csrf_token
from ..services.money import CURRENCIES, fmt, symbol

WEB_DIR = Path(__file__).resolve().parent
settings = get_settings()
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))
templates.env.autoescape = True
templates.env.globals.update(APP_NAME=APP_NAME, SHORT_NAME=SHORT_NAME, DEVELOPER=DEVELOPER, VERSION=__version__,
                             DEMO_MODE=settings.demo_mode, FRAMED=settings.framed, ALLOW_SIGNUP=settings.allow_signup,
                             CURRENCIES=CURRENCIES)
templates.env.filters["money"] = lambda v, code="USD", d=2: fmt(v, code, decimals=d)
templates.env.filters["sym"] = symbol

DbDep = Annotated[Session, Depends(get_db)]
_state = {"setup_done": False}


class LoginRequired(Exception):
    pass


class SetupRequired(Exception):
    pass


def setup_needed(db: Session) -> bool:
    if settings.demo_mode or _state["setup_done"]:
        return False
    if db.scalar(select(User.id).where(User.is_admin.is_(True)).limit(1)) is not None:
        _state["setup_done"] = True
        return False
    return True


def session_version(user: User) -> str:
    return user.password_hash[-16:]


def login_session(request: Request, user: User) -> None:
    request.session.clear()
    request.session["uid"] = user.id
    request.session["pwv"] = session_version(user)
    csrf_token(request)


def get_user(request: Request, db: Session) -> User | None:
    uid = request.session.get("uid")
    if not isinstance(uid, int):
        return None
    user = db.get(User, uid)
    if user is None or not user.is_active or request.session.get("pwv") != session_version(user):
        request.session.clear()
        return None
    return user


def require_user(request: Request, db: DbDep) -> User:
    if setup_needed(db):
        raise SetupRequired()
    user = get_user(request, db)
    if user is None:
        raise LoginRequired()
    return user


UserDep = Annotated[User, Depends(require_user)]


def require_admin(user: UserDep) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=404)
    return user


AdminDep = Annotated[User, Depends(require_admin)]


def flash(request: Request, message: str, kind: str = "ok") -> None:
    items = list(request.session.get("flash", []))[-4:]
    items.append([kind, message])
    request.session["flash"] = items


def render(request: Request, name: str, ctx: dict | None = None, status_code: int = 200, user: User | None = None):
    context = dict(ctx or {})
    context.setdefault("user", user)
    context["cur"] = (user.currency if user else "USD") or "USD"
    context["csrf_token"] = csrf_token(request)
    context["flashes"] = request.session.pop("flash", [])
    context["path"] = request.url.path
    return templates.TemplateResponse(request, name, context, status_code=status_code)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
