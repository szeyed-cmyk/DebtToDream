# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Start uvicorn on 127.0.0.1:8000 and (with --open) open the browser."""
from __future__ import annotations

import sys
import threading
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import uvicorn  # noqa: E402

URL = "http://127.0.0.1:8000"

if __name__ == "__main__":
    if "--open" in sys.argv:
        threading.Timer(2.0, lambda: webbrowser.open(URL)).start()
    print(f"DebtToDream Planner is running at {URL}  (press Ctrl+C to stop)")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, app_dir=str(Path(__file__).resolve().parent.parent))
