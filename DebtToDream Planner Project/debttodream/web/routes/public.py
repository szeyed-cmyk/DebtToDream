# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Landing page, sign-in, sign-up, sign-out, one-click demo logins and first-run setup."""
from __future__ import annotations

import hmac

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from ...models import User, utcnow
from ...security import ratelimit
from ...security.passwords import (
    generate_recovery_code,
    hash_password,
    normalize_recovery_code,
    password_problems,
    verify_password,
)
from ...services import demo
from ...services.validate import FormError, text
from ...services.validate import username as clean_username
from ..core import DbDep, _state, client_ip, flash, get_user, login_session, render, settings, setup_needed

router = APIRouter()


def _go(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)


@router.get("/")
def landing(request: Request, db: DbDep):
    if setup_needed(db):
        return _go("/setup")
    user = get_user(request, db)
    if settings.demo_mode:
        return render(request, "landing.html", {}, user=user)
    return _go("/dashboard" if user else "/login")


@router.get("/about")
def about(request: Request, db: DbDep):
    return render(request, "about.html", {}, user=get_user(request, db))


@router.get("/login")
def login_page(request: Request, db: DbDep):
    if setup_needed(db):
        return _go("/setup")
    if get_user(request, db):
        return _go("/dashboard")
    return render(request, "login.html", {"username": ""})


@router.post("/login")
async def login(request: Request, db: DbDep):
    form = await request.form()
    uname = str(form.get("username") or "").strip().lower()[:40]
    password = str(form.get("password") or "")[:128]
    ip = client_ip(request)
    if ratelimit.login_ip.blocked(ip) or ratelimit.login_user.blocked(uname):
        return render(request, "login.html", {"username": uname,
                      "error": "Too many failed attempts. Please wait 15 minutes and try again."}, status_code=429)
    user = db.scalar(select(User).where(User.username == uname)) if uname else None
    ok = verify_password(user.password_hash if user else None, password)
    if not ok or user is None or not user.is_active:
        ratelimit.login_ip.hit(ip)
        ratelimit.login_user.hit(uname)
        return render(request, "login.html", {"username": uname, "error": "Wrong username or password."}, status_code=400)
    ratelimit.login_user.reset(uname)
    if user.is_demo and not user.is_admin:
        demo.clear_user_data(db, user)
        demo.seed_user_data(db, user)
    user.last_login = utcnow()
    db.commit()
    login_session(request, user)
    return _go("/admin" if user.is_admin and not user.is_demo else "/dashboard")


@router.get("/signup")
def signup_page(request: Request, db: DbDep):
    if not settings.allow_signup:
        raise HTTPException(status_code=404)
    if setup_needed(db):
        return _go("/setup")
    return render(request, "signup.html", {"form": {}})


@router.post("/signup")
async def signup(request: Request, db: DbDep):
    if not settings.allow_signup or setup_needed(db):
        raise HTTPException(status_code=404)
    form = await request.form()
    data = {"display_name": str(form.get("display_name") or "")[:80], "username": str(form.get("username") or "")[:40],
            }
    password, confirm = str(form.get("password") or "")[:200], str(form.get("confirm") or "")[:200]
    ip = client_ip(request)
    try:
        if ratelimit.signup_ip.blocked(ip):
            raise FormError("Too many new accounts from this network. Try again later.")
        name = text(data["display_name"], "Your name", 80)
        uname = clean_username(data["username"])
        if uname.startswith("demo"):
            raise FormError("That username is reserved. Please choose another.")
        problems = password_problems(password, uname)
        if problems:
            raise FormError(" ".join(problems))
        if password != confirm:
            raise FormError("The two passwords do not match.")
        if db.scalar(select(User.id).where(User.username == uname)):
            raise FormError("That username is taken. Please choose another.")
    except FormError as e:
        return render(request, "signup.html", {"form": data, "error": str(e)}, status_code=400)
    ratelimit.signup_ip.hit(ip)
    code = generate_recovery_code()
    user = User(username=uname, display_name=name, password_hash=hash_password(password),
                recovery_code_hash=hash_password(normalize_recovery_code(code)))
    db.add(user)
    db.commit()
    login_session(request, user)
    flash(request, "Welcome! Start by adding your debts, then a savings goal.")
    request.session["recovery_show"] = {"code": code, "mode": "signup"}
    return _go("/recovery-code")


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return _go("/")


def _landing(request: Request, db, error: str = "", status_code: int = 200):
    return render(request, "landing.html", {"demo_error": error}, status_code=status_code, user=get_user(request, db))


@router.post("/demo/login")
async def demo_form_login(request: Request, db: DbDep):
    """Landing-page demo login: the Demo User block (demo_fill=1), typed DEMO_PASSWORD, or a normal account."""
    if not settings.demo_mode:
        raise HTTPException(status_code=404)
    form = await request.form()
    uname = str(form.get("username") or "").strip().lower()[:40]
    password = str(form.get("password") or "")[:128]
    filled = str(form.get("demo_fill") or "") == "1"
    ip = client_ip(request)
    if ratelimit.login_ip.blocked(ip) or ratelimit.login_user.blocked(uname):
        return _landing(request, db, "Too many failed attempts. Please wait 15 minutes and try again.", 429)

    if uname == "demo":
        typed_ok = bool(settings.demo_password) and hmac.compare_digest(password.encode(), settings.demo_password.encode())
        if filled or typed_ok:
            if ratelimit.demo_ip.blocked(ip):
                return _landing(request, db, "Too many demo sessions. Please wait a few minutes.", 429)
            ratelimit.demo_ip.hit(ip)
            user = demo.create_sandbox(db)
            user.last_login = utcnow()
            db.commit()
            login_session(request, user)
            return _go("/dashboard")
    else:
        user = db.scalar(select(User).where(User.username == uname)) if uname else None
        ok = verify_password(user.password_hash if user else None, password)
        if ok and user is not None and user.is_active:
            ratelimit.login_user.reset(uname)
            user.last_login = utcnow()
            db.commit()
            login_session(request, user)
            return _go("/admin" if user.is_admin and not user.is_demo else "/dashboard")
    ratelimit.login_ip.hit(ip)
    ratelimit.login_user.hit(uname)
    return _landing(request, db, "Wrong username or password. Click the Demo User block to fill in the demo login.", 400)


@router.post("/demo/{role}")
def demo_login(role: str, request: Request, db: DbDep):
    if not settings.demo_mode or role not in ("user", "admin"):
        raise HTTPException(status_code=404)
    ip = client_ip(request)
    if role == "user":
        if ratelimit.demo_ip.blocked(ip):
            raise HTTPException(status_code=429, detail="Too many demo sessions. Please wait a few minutes.")
        ratelimit.demo_ip.hit(ip)
        user = demo.create_sandbox(db)
    else:
        user = db.scalar(select(User).where(User.username == "demoadmin"))
        if user is None:
            raise HTTPException(status_code=404)
    user.last_login = utcnow()
    db.commit()
    login_session(request, user)
    return _go("/admin" if role == "admin" else "/dashboard")


@router.get("/setup")
def setup_page(request: Request, db: DbDep):
    if not setup_needed(db):
        return _go("/")
    return render(request, "setup.html", {"form": {"username": "admin"}})


@router.post("/setup")
async def setup(request: Request, db: DbDep):
    if not setup_needed(db):
        raise HTTPException(status_code=404)
    form = await request.form()
    data = {"display_name": str(form.get("display_name") or "")[:80], "username": str(form.get("username") or "")[:40],
            }
    password, confirm = str(form.get("password") or "")[:200], str(form.get("confirm") or "")[:200]
    try:
        name = text(data["display_name"], "Full name", 80)
        uname = clean_username(data["username"])
        problems = password_problems(password, uname)
        if problems:
            raise FormError(" ".join(problems))
        if password != confirm:
            raise FormError("The two passwords do not match.")
        if db.scalar(select(User.id).where(User.username == uname)):
            raise FormError("That username is taken.")
    except FormError as e:
        return render(request, "setup.html", {"form": data, "error": str(e)}, status_code=400)
    code = generate_recovery_code()
    user = User(username=uname, display_name=name, is_admin=True, password_hash=hash_password(password),
                recovery_code_hash=hash_password(normalize_recovery_code(code)))
    db.add(user)
    db.commit()
    _state["setup_done"] = True
    login_session(request, user)
    flash(request, "Your admin account is ready.")
    request.session["recovery_show"] = {"code": code, "mode": "signup"}
    return _go("/recovery-code")
