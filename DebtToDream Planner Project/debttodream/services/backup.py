# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Per-user JSON backup export and strictly validated restore."""
from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from .demo import clear_user_data
from .money import CURRENCIES
from .planning import DEBT_KINDS, LIMITS
from .validate import FormError, a_date, choice, money, percent, text

FORMAT = "debttodream-backup"
VERSION = 1
MAX_BYTES = 2 * 1024 * 1024


def _m(v) -> str:
    return f"{Decimal(v or 0):.2f}"


def export_user(db: Session, user) -> bytes:
    from ..models import BudgetCategory  # noqa: F401
    from .planning import debts_of, events_of, goals_of, snapshots_of
    goals = goals_of(db, user)
    data = {
        "format": FORMAT,
        "version": VERSION,
        "exported_on": date.today().isoformat(),
        "preferences": {"display_name": user.display_name, "currency": user.currency, "strategy": user.strategy,
                        "extra_payment": _m(user.extra_payment),
                        "plan_title": user.plan_title or "My Plan"},
        "debts": [{"name": d.name, "kind": d.kind, "balance": _m(d.balance), "apr": _m(d.apr),
                   "min_payment": _m(d.min_payment)} for d in debts_of(db, user)],
        "goals": [{"key": f"g{i}", "name": g.name, "target_amount": _m(g.target_amount),
                   "target_date": g.target_date.isoformat(), "current_saved": _m(g.current_saved),
                   "deposits": [{"amount": _m(x.amount), "deposit_date": x.deposit_date.isoformat(), "note": x.note}
                                for x in reversed(g.deposits)]} for i, g in enumerate(goals)],
        "events": [{"name": e.name, "event_date": e.event_date.isoformat(), "total_budget": _m(e.total_budget),
                    "goal": next((f"g{i}" for i, g in enumerate(goals) if g.id == e.goal_id), None),
                    "categories": [{"name": c.name, "planned": _m(c.planned), "actual": _m(c.actual)}
                                   for c in e.categories]} for e in events_of(db, user)],
        "snapshots": [{"snap_date": s.snap_date.isoformat(), "total_debt": _m(s.total_debt),
                       "total_saved": _m(s.total_saved), "payment_made": _m(s.payment_made), "note": s.note}
                      for s in snapshots_of(db, user)],
    }
    return json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")


def _no_dupes(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate key")
        out[k] = v
    return out


def _reject_constant(value):
    raise ValueError("invalid number")


def _list(data, key, limit_key):
    items = data.get(key, [])
    if not isinstance(items, list):
        raise FormError(f"Backup field '{key}' must be a list.")
    if len(items) > LIMITS[limit_key]:
        raise FormError(f"Backup contains too many entries in '{key}'.")
    for item in items:
        if not isinstance(item, dict):
            raise FormError(f"Backup entries in '{key}' must be objects.")
    return items


def _s(v):
    if isinstance(v, (int, float, str)) or v is None:
        return v
    raise FormError("Backup contains a value of an unexpected type.")


def parse(raw: bytes) -> dict:
    if len(raw) > MAX_BYTES:
        raise FormError("The backup file is larger than 2 MB.")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_no_dupes, parse_constant=_reject_constant)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise FormError("This is not a valid backup file (invalid JSON).") from None
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise FormError("This file is not a DebtToDream Planner backup.")
    if data.get("version") != VERSION:
        raise FormError("This backup version is not supported.")
    prefs = data.get("preferences", {})
    if not isinstance(prefs, dict):
        raise FormError("Backup preferences are invalid.")
    out: dict = {"preferences": {
        "display_name": text(_s(prefs.get("display_name")), "Display name", 80, required=False),
        "currency": choice(_s(prefs.get("currency")), CURRENCIES, "USD"),
        "strategy": choice(_s(prefs.get("strategy")), ("snowball", "avalanche"), "avalanche"),
        "extra_payment": money(_s(prefs.get("extra_payment")), "Extra monthly payment", Decimal("0"), Decimal("10000000")),
        "plan_title": text(_s(prefs.get("plan_title")), "PDF plan title", 80, required=False) or "My Plan",
    }}
    out["debts"] = [{"name": text(_s(d.get("name")), "Debt name", 80),
                     "kind": choice(_s(d.get("kind")), DEBT_KINDS, "other"),
                     "balance": money(_s(d.get("balance")), "Balance", Decimal("0.01"), Decimal("100000000")),
                     "apr": percent(_s(d.get("apr")), "APR", Decimal("100")),
                     "min_payment": money(_s(d.get("min_payment")), "Minimum payment", Decimal("0"), Decimal("10000000"))}
                    for d in _list(data, "debts", "debts")]
    goals, keys, total_deposits = [], set(), 0
    for g in _list(data, "goals", "goals"):
        key = g.get("key")
        key = key if isinstance(key, str) and len(key) <= 20 and key not in keys else None
        if key:
            keys.add(key)
        deposits = g.get("deposits", [])
        if not isinstance(deposits, list) or not all(isinstance(x, dict) for x in deposits):
            raise FormError("Backup deposits are invalid.")
        total_deposits += len(deposits)
        if total_deposits > 3000:
            raise FormError("Backup contains too many deposits.")
        goals.append({"key": key, "name": text(_s(g.get("name")), "Goal name", 80),
                      "target_amount": money(_s(g.get("target_amount")), "Target amount", Decimal("1"), Decimal("100000000")),
                      "target_date": a_date(_s(g.get("target_date")), "Target date"),
                      "current_saved": money(_s(g.get("current_saved")), "Saved so far"),
                      "deposits": [{"amount": money(_s(x.get("amount")), "Deposit", Decimal("0.01"), Decimal("10000000")),
                                    "deposit_date": a_date(_s(x.get("deposit_date")), "Deposit date"),
                                    "note": text(_s(x.get("note")), "Note", 120, required=False)} for x in deposits]})
    out["goals"] = goals
    events = []
    for e in _list(data, "events", "events"):
        cats = e.get("categories", [])
        if not isinstance(cats, list) or not all(isinstance(c, dict) for c in cats):
            raise FormError("Backup categories are invalid.")
        if len(cats) > LIMITS["categories"]:
            raise FormError("Backup contains too many categories in one event.")
        ref = e.get("goal")
        events.append({"name": text(_s(e.get("name")), "Event name", 80),
                       "event_date": a_date(_s(e.get("event_date")), "Event date"),
                       "total_budget": money(_s(e.get("total_budget")), "Total budget"),
                       "goal": ref if isinstance(ref, str) and ref in keys else None,
                       "categories": [{"name": text(_s(c.get("name")), "Category name", 60),
                                       "planned": money(_s(c.get("planned")), "Planned"),
                                       "actual": money(_s(c.get("actual")), "Actual")} for c in cats]})
    out["events"] = events
    snaps = data.get("snapshots", [])
    if not isinstance(snaps, list) or not all(isinstance(s, dict) for s in snaps):
        raise FormError("Backup snapshots are invalid.")
    if len(snaps) > LIMITS["snapshots"]:
        raise FormError("Backup contains too many snapshots.")
    out["snapshots"] = [{"snap_date": a_date(_s(s.get("snap_date")), "Snapshot date"),
                         "total_debt": money(_s(s.get("total_debt")), "Total debt"),
                         "total_saved": money(_s(s.get("total_saved")), "Total saved"),
                         "payment_made": money(_s(s.get("payment_made")), "Payments made"),
                         "note": text(_s(s.get("note")), "Note", 120, required=False)} for s in snaps]
    return out


def restore(db: Session, user, data: dict) -> None:
    """Replace the user's own data. Caller commits; any error must roll back."""
    from ..models import BudgetCategory, Debt, Deposit, Event, SavingsGoal, Snapshot
    clear_user_data(db, user)
    prefs = data["preferences"]
    if prefs["display_name"]:
        user.display_name = prefs["display_name"]
    user.currency, user.strategy, user.extra_payment = prefs["currency"], prefs["strategy"], prefs["extra_payment"]
    user.plan_title = prefs.get("plan_title") or "My Plan"
    for d in data["debts"]:
        db.add(Debt(user_id=user.id, **d))
    goal_ids: dict[str, int] = {}
    for g in data["goals"]:
        goal = SavingsGoal(user_id=user.id, name=g["name"], target_amount=g["target_amount"],
                           target_date=g["target_date"], current_saved=g["current_saved"])
        db.add(goal)
        db.flush()
        if g["key"]:
            goal_ids[g["key"]] = goal.id
        for x in g["deposits"]:
            db.add(Deposit(user_id=user.id, goal_id=goal.id, **x))
    for e in data["events"]:
        event = Event(user_id=user.id, name=e["name"], event_date=e["event_date"], total_budget=e["total_budget"],
                      goal_id=goal_ids.get(e["goal"]) if e["goal"] else None)
        db.add(event)
        db.flush()
        for i, c in enumerate(e["categories"]):
            db.add(BudgetCategory(user_id=user.id, event_id=event.id, sort=i, **c))
    for s in data["snapshots"]:
        db.add(Snapshot(user_id=user.id, **s))
    db.flush()
