# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""FastAPI application factory: middleware, routers, error pages and startup."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from .. import APP_NAME, __version__
from ..config import get_settings
from ..db import SessionLocal, init_db
from ..security.csrf import csrf_guard
from ..security.headers import SecurityHeadersMiddleware
from ..services import demo
from .core import WEB_DIR, LoginRequired, SetupRequired, get_user, render
from .routes import admin, backup, money_pages, public, pwa, recovery

log = logging.getLogger("debttodream")
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if settings.demo_mode:
        with SessionLocal() as db:
            demo.ensure_demo_accounts(db, settings)
            demo.cleanup_sandboxes(db)
    yield


app = FastAPI(title=APP_NAME, version=__version__, lifespan=lifespan, docs_url=None, redoc_url=None,
              openapi_url=None, dependencies=[Depends(csrf_guard)])
app.add_middleware(SessionMiddleware, secret_key=settings.secret_key, session_cookie="dtd_session",
                   max_age=settings.session_max_age, same_site="none" if settings.framed else "lax",
                   https_only=settings.secure_cookies)
app.add_middleware(SecurityHeadersMiddleware, settings=settings)
app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")
for module in (public, recovery, money_pages, backup, admin, pwa):
    app.include_router(module.router)


def _user_for_error(request: Request):
    try:
        with SessionLocal() as db:
            return get_user(request, db)
    except Exception:  # noqa: BLE001 - never fail while rendering an error page
        return None


@app.exception_handler(LoginRequired)
async def _login_required(request: Request, _exc: LoginRequired):
    return RedirectResponse("/login", status_code=303)


@app.exception_handler(SetupRequired)
async def _setup_required(request: Request, _exc: SetupRequired):
    return RedirectResponse("/setup", status_code=303)


@app.exception_handler(StarletteHTTPException)
async def _http_error(request: Request, exc: StarletteHTTPException):
    titles = {403: "Not allowed", 404: "Page not found", 405: "Not allowed", 429: "Too many requests"}
    detail = exc.detail if exc.status_code in (403, 429) and isinstance(exc.detail, str) else ""
    return render(request, "error.html", {"code": exc.status_code, "title": titles.get(exc.status_code, "Error"),
                                          "detail": detail}, status_code=exc.status_code, user=_user_for_error(request))


@app.exception_handler(RequestValidationError)
async def _validation_error(request: Request, _exc: RequestValidationError):
    return render(request, "error.html", {"code": 404, "title": "Page not found", "detail": ""}, status_code=404,
                  user=_user_for_error(request))
