# DebtToDream Planner - smoke tests. Developer: Syed Abue Tayeb Al-Zeyed
# Run from the ZIP root:  py -m pytest tests   (needs pytest + httpx)
import hashlib
import os
import re
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ROOT / "DebtToDream Planner Project"
sys.path.insert(0, str(PROJECT))
os.environ.update(APP_ENV="development", DEMO_MODE="true", DATABASE_URL="sqlite:///" + str(ROOT / "tests" / "smoke.db"))

FORBIDDEN = {"283d8809025fcc7107c8ebc4edd9c20f9070b0317981e1753d6ab14dc8e3a28f",
             "576ba7c2e4abb7184ca409154dbbbd5306c1a80747fbce4148ea6271fd21e776"}


def test_payoff_math():
    from debttodream.calc import DebtIn, simulate
    r = simulate([DebtIn(1, "A", Decimal("1000"), Decimal("12"), Decimal("100"))], Decimal("0"), "avalanche")
    assert r.months == 11 and r.total_interest == Decimal("58.98")


def test_pages_and_pdf():
    from fastapi.testclient import TestClient
    from main import app
    with TestClient(app) as c:
        token = re.search(r'name="csrf_token" value="([^"]+)"', c.get("/").text).group(1)
        assert c.post("/demo/user", data={"csrf_token": token}).status_code == 200
        for page in ("/dashboard", "/debts", "/plan", "/goals", "/events", "/charts", "/settings"):
            assert c.get(page).status_code == 200
        assert c.get("/export.pdf").content[:4] == b"%PDF"
        assert c.post("/debts", data={"name": "x"}).status_code == 403


def test_no_forbidden_tokens():
    for path in ROOT.rglob("*"):
        if path.is_file() and ".venv" not in path.parts and path.suffix in {".py", ".html", ".md", ".js", ".css", ".txt", ".yml", ".yaml", ".sql", ".bat", ".sh"}:
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            words = set(re.findall(r"[a-z]{5,6}", text))
            assert not {hashlib.sha256(w.encode()).hexdigest() for w in words} & FORBIDDEN, path
