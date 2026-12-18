# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Security headers middleware with a strict Content-Security-Policy (no inline scripts)."""
from __future__ import annotations

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ..config import Settings

VIBE96_ORIGIN = "https://vibe96.com"


def build_csp(s: Settings) -> str:
    script = ["'self'"]
    connect = ["'self'"]
    img = ["'self'", "data:", "blob:"]
    frame = "'none'"
    if s.framed:
        script.append(VIBE96_ORIGIN)
        connect.append(VIBE96_ORIGIN)
        img.append(VIBE96_ORIGIN)
        frame = " ".join(["'self'", *s.frame_ancestors])
    parts = [
        "default-src 'self'",
        "script-src " + " ".join(script),
        "style-src 'self'",
        "img-src " + " ".join(img),
        "font-src 'self'",
        "connect-src " + " ".join(connect),
        "manifest-src 'self'",
        "worker-src 'self'",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'self'",
        "frame-ancestors " + frame,
    ]
    return "; ".join(parts)


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp, settings: Settings):
        self.app, self.settings = app, settings
        self.csp = build_csp(settings).encode()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        https = scope.get("scheme") == "https"
        path = scope.get("path", "")

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"server"]
                names = {k.lower() for k, _ in headers}
                add = [
                    (b"content-security-policy", self.csp),
                    (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"strict-origin-when-cross-origin"),
                    (b"permissions-policy", b"geolocation=(), camera=(), microphone=(), payment=(), usb=(), interest-cohort=()"),
                    (b"cross-origin-opener-policy", b"same-origin"),
                    (b"x-permitted-cross-domain-policies", b"none"),
                ]
                if not self.settings.framed:
                    add.append((b"x-frame-options", b"DENY"))
                if https:
                    add.append((b"strict-transport-security", b"max-age=31536000; includeSubDomains"))
                if not path.startswith("/static/") and b"cache-control" not in names:
                    add.append((b"cache-control", b"no-store"))
                message["headers"] = headers + add
            await send(message)

        await self.app(scope, receive, send_wrapper)
