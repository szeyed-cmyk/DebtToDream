# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Argon2id password hashing, a password strength policy and one-time recovery codes."""
from __future__ import annotations

import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_ph = PasswordHasher()
_DUMMY = _ph.hash(secrets.token_urlsafe(16))
MIN_LEN = 10


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(stored: str | None, password: str) -> bool:
    """Constant-ish time: a missing user still costs one Argon2 verification."""
    try:
        return _ph.verify(stored or _DUMMY, password) and stored is not None
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def unusable_hash() -> str:
    return _ph.hash(secrets.token_urlsafe(32))


def password_problems(password: str, username: str = "") -> list[str]:
    problems = []
    if len(password) < MIN_LEN:
        problems.append(f"Use at least {MIN_LEN} characters.")
    if len(password) > 128:
        problems.append("Use at most 128 characters.")
    classes = sum([any(c.islower() for c in password), any(c.isupper() for c in password),
                   any(c.isdigit() for c in password), any(not c.isalnum() for c in password)])
    if classes < 3:
        problems.append("Mix at least three of: lowercase, uppercase, numbers, symbols.")
    if username and username.lower() in password.lower():
        problems.append("The password must not contain your username.")
    return problems


RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no I, O, 0 or 1 to avoid mix-ups


def generate_recovery_code() -> str:
    """Return a new 80-bit recovery code formatted as XXXX-XXXX-XXXX-XXXX."""
    raw = "".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(16))
    return "-".join(raw[i:i + 4] for i in range(0, 16, 4))


def normalize_recovery_code(raw: str) -> str:
    """Strip spaces and hyphens and uppercase, so 'abcd efgh-...' matches 'ABCD-EFGH-...'."""
    return "".join(ch for ch in str(raw or "") if not ch.isspace() and ch != "-").upper()[:64]
