# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Strict server-side form validation. Money is parsed as Decimal with bounds."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation

_CTRL = re.compile(r"[\x00-\x1f\x7f]")
USERNAME_RE = re.compile(r"^[a-z0-9_.-]{3,40}$")
MONEY_MAX = Decimal("100000000")


class FormError(ValueError):
    pass


def text(value, label: str, max_len: int = 80, required: bool = True) -> str:
    s = _CTRL.sub("", str(value or "")).strip()
    if required and not s:
        raise FormError(f"{label} is required.")
    if len(s) > max_len:
        raise FormError(f"{label} must be at most {max_len} characters.")
    return s


def money(value, label: str, minimum: Decimal = Decimal("0"), maximum: Decimal = MONEY_MAX) -> Decimal:
    raw = str(value or "").replace(",", "").strip()
    if raw == "":
        raw = "0"
    try:
        d = Decimal(raw)
    except InvalidOperation:
        raise FormError(f"{label} must be a number.") from None
    if not d.is_finite():
        raise FormError(f"{label} must be a number.")
    d = d.quantize(Decimal("0.01"))
    if d < minimum or d > maximum:
        raise FormError(f"{label} must be between {minimum:,} and {maximum:,}.")
    return d


def percent(value, label: str, maximum: Decimal = Decimal("100")) -> Decimal:
    return money(value, label, Decimal("0"), maximum)


def a_date(value, label: str, earliest: date = date(2000, 1, 1), latest: date = date(2100, 12, 31)) -> date:
    try:
        d = date.fromisoformat(str(value or "").strip())
    except ValueError:
        raise FormError(f"{label} must be a valid date.") from None
    if d < earliest or d > latest:
        raise FormError(f"{label} must be between {earliest.isoformat()} and {latest.isoformat()}.")
    return d


def choice(value, options, default: str) -> str:
    v = str(value or "").strip()
    return v if v in options else default


def username(value) -> str:
    u = str(value or "").strip().lower()
    if not USERNAME_RE.match(u):
        raise FormError("Username: 3-40 characters, letters, numbers, dot, dash or underscore.")
    return u


