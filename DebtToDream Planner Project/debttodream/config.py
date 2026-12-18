# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Settings come only from environment variables (a local .env file is read for convenience)."""
from __future__ import annotations

import logging
import os
import re
import secrets
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
log = logging.getLogger("debttodream")
_ORIGIN_RE = re.compile(r"^https://(\*\.)?[a-z0-9-]+(\.[a-z0-9-]+)*(:\d{1,5})?$")


def _load_dotenv() -> None:
    env_file = PROJECT_DIR / ".env"
    if not env_file.is_file():
        return
    for raw in env_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        return "sqlite:///" + (DATA_DIR / "debttodream.db").as_posix()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


@dataclass(frozen=True)
class Settings:
    app_env: str
    production: bool
    secret_key: str
    database_url: str
    demo_mode: bool
    demo_password: str
    frame_ancestors: tuple[str, ...]
    allow_signup: bool
    secure_cookies: bool
    session_max_age: int

    @property
    def framed(self) -> bool:
        return bool(self.frame_ancestors)


@lru_cache
def get_settings() -> Settings:
    _load_dotenv()
    app_env = os.environ.get("APP_ENV", "production").strip().lower()
    production = app_env not in ("development", "dev", "local")
    secret = os.environ.get("SECRET_KEY", "").strip()
    if len(secret) < 32:
        if production:
            raise RuntimeError("SECRET_KEY (32+ random characters) is required when APP_ENV=production.")
        log.warning("SECRET_KEY not set - using a temporary key; sessions end when the server restarts.")
        secret = secrets.token_urlsafe(48)
    origins = []
    for token in os.environ.get("FRAME_ANCESTORS", "").split():
        token = token.strip().lower()
        if _ORIGIN_RE.match(token):
            origins.append(token)
        elif token:
            log.warning("Ignoring invalid FRAME_ANCESTORS entry: %r", token)
    framed = bool(origins)
    return Settings(
        app_env=app_env,
        production=production,
        secret_key=secret,
        database_url=_database_url(),
        demo_mode=_bool("DEMO_MODE"),
        demo_password=os.environ.get("DEMO_PASSWORD", ""),
        frame_ancestors=tuple(origins),
        allow_signup=_bool("ALLOW_SIGNUP", True),
        secure_cookies=framed or _bool("SESSION_COOKIE_SECURE", production),
        session_max_age=max(900, min(int(os.environ.get("SESSION_MAX_AGE", "43200") or 43200), 2592000)),
    )
