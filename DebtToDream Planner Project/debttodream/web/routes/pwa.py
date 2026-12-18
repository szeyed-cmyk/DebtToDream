# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""PWA manifest, service worker, health check and robots.txt."""
from __future__ import annotations

from functools import cache

from fastapi import APIRouter
from fastapi.responses import JSONResponse, RedirectResponse, Response

from ... import APP_NAME, SHORT_NAME, __version__
from ..core import WEB_DIR

router = APIRouter()


@router.get("/manifest.webmanifest")
def manifest():
    v = __version__
    data = {
        "name": APP_NAME, "short_name": SHORT_NAME, "id": "/", "start_url": "/dashboard?source=pwa", "scope": "/",
        "display": "standalone", "orientation": "portrait", "background_color": "#F6F8FB", "theme_color": "#0F766E",
        "description": "Plan your debt payoff and save for your wedding or big event.",
        "lang": "en", "categories": ["finance", "productivity"],
        "icons": [
            {"src": f"/static/icons/icon-192.png?v={v}", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": f"/static/icons/icon-512.png?v={v}", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": f"/static/icons/maskable-512.png?v={v}", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
        "shortcuts": [{"name": "Payoff plan", "url": "/plan"}, {"name": "Savings goals", "url": "/goals"}],
    }
    return JSONResponse(data, media_type="application/manifest+json", headers={"Cache-Control": "public, max-age=3600"})


@cache
def _sw() -> str:
    return (WEB_DIR / "static" / "js" / "sw-src.js").read_text(encoding="utf-8").replace("__VERSION__", __version__)


@router.get("/sw.js")
def service_worker():
    return Response(_sw(), media_type="text/javascript", headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})


@router.get("/favicon.ico")
def favicon():
    return RedirectResponse(f"/static/icons/icon-192.png?v={__version__}", status_code=301)


@router.get("/healthz")
def healthz():
    return {"status": "ok"}


@router.get("/robots.txt")
def robots():
    return Response("User-agent: *\nAllow: /$\nDisallow: /\n", media_type="text/plain")
