# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""One-time recovery codes: shown once after sign-up, used to reset a forgotten password, rotated on every use."""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from ...models import User
from ...security import ratelimit
from ...security.passwords import (
    generate_recovery_code,
    hash_password,
    normalize_recovery_code,
    password_problems,
    verify_password,
)
from ..core import DbDep, UserDep, client_ip, flash, get_user, render

router = APIRouter()
GENERIC = "Wrong username or recovery code."


def _go(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)


@router.get("/recovery-code")
def recovery_code_page(request: Request, db: DbDep):
    """Show the freshly generated recovery code exactly once (popped from the session)."""
    shown = request.session.pop("recovery_show", None)
    user = get_user(request, db)
    if not isinstance(shown, dict) or not shown.get("code"):
        if user:
            return _go("/settings")
        return _go("/login")
    mode = shown.get("mode") if shown.get("mode") in ("signup", "reset", "settings") else "signup"
    if mode != "reset" and user is None:
        return _go("/login")
    return render(request, "recovery_code.html", {"code": str(shown["code"]), "mode": mode}, user=user)


@router.get("/forgot-password")
def forgot_page(request: Request, db: DbDep):
    if get_user(request, db):
        return _go("/settings")
    return render(request, "forgot_password.html", {"form": {}})


@router.post("/forgot-password")
async def forgot(request: Request, db: DbDep):
    form = await request.form()
    data = {"username": str(form.get("username") or "")[:40]}
    raw_code = str(form.get("recovery_code") or "")[:64]
    new, confirm = str(form.get("password") or "")[:200], str(form.get("confirm") or "")[:200]
    ip = client_ip(request)
    uname = data["username"].strip().lower()

    def fail(message: str, status: int = 400):
        return render(request, "forgot_password.html", {"form": data, "error": message}, status_code=status)

    if ratelimit.forgot_ip.blocked(ip) or (uname and ratelimit.forgot_user.blocked(uname)):
        return fail("Too many attempts. Please wait 15 minutes and try again.", 429)
    ratelimit.forgot_ip.hit(ip)
    if uname:
        ratelimit.forgot_user.hit(uname)

    user = db.scalar(select(User).where(User.username == uname)) if uname else None
    code = normalize_recovery_code(raw_code)
    usable = user is not None and user.is_active and not user.is_demo and bool(user.recovery_code_hash)
    ok = verify_password(user.recovery_code_hash if usable else None, code) and usable and bool(code)
    if not ok:
        return fail(GENERIC)

    problems = password_problems(new, user.username)
    if problems:
        return fail(" ".join(problems))
    if new != confirm:
        return fail("The two passwords do not match.")

    fresh = generate_recovery_code()
    user.password_hash = hash_password(new)
    user.recovery_code_hash = hash_password(normalize_recovery_code(fresh))
    db.commit()
    ratelimit.forgot_user.reset(uname)
    ratelimit.login_user.reset(uname)
    request.session.clear()
    request.session["recovery_show"] = {"code": fresh, "mode": "reset"}
    return _go("/recovery-code")


@router.post("/settings/recovery-code")
async def regenerate(request: Request, db: DbDep, user: UserDep):
    if user.is_demo:
        flash(request, "Recovery codes are turned off for demo accounts.", "warn")
        return _go("/settings")
    form = await request.form()
    current = str(form.get("current_password") or "")[:200]
    key = f"{user.id}"
    if ratelimit.recovery_pw.blocked(key):
        flash(request, "Too many wrong passwords. Please wait 15 minutes and try again.", "error")
        return _go("/settings#recovery")
    if not verify_password(user.password_hash, current):
        ratelimit.recovery_pw.hit(key)
        flash(request, "Your current password is not correct.", "error")
        return _go("/settings#recovery")
    ratelimit.recovery_pw.reset(key)
    code = generate_recovery_code()
    user.recovery_code_hash = hash_password(normalize_recovery_code(code))
    db.commit()
    request.session["recovery_show"] = {"code": code, "mode": "settings"}
    return _go("/recovery-code")
