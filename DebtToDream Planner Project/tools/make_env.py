# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
r"""Create a local .env with a fresh random SECRET_KEY. Never writes or prints any password.

    py tools\make_env.py          normal mode (first launch asks you to create the admin password)
    py tools\make_env.py --demo   demo mode (you will be asked for a demo password, or demo buttons only)
"""
from __future__ import annotations

import getpass
import secrets
import sys
from pathlib import Path

ENV = Path(__file__).resolve().parent.parent / ".env"


def main() -> None:
    if ENV.exists():
        print(".env already exists - leaving it unchanged.")
        return
    demo = "--demo" in sys.argv
    lines = ["# Local settings created by tools/make_env.py - keep this file private.",
             "APP_ENV=development", f"SECRET_KEY={secrets.token_urlsafe(48)}", f"DEMO_MODE={'true' if demo else 'false'}"]
    if demo and sys.stdin.isatty():
        pw = getpass.getpass("Optional demo password for typed sign-in (leave empty for one-click buttons only): ")
        if pw:
            lines.append(f"DEMO_PASSWORD={pw}")
    ENV.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Created .env with a new random SECRET_KEY.")


if __name__ == "__main__":
    main()
