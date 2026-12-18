# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Signed-in pages: dashboard, debts, payoff plan, savings goals, event budget, charts, PDF, settings.

Every query is scoped to the signed-in user; another user's IDs return 404.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse, Response

from ...calc import add_months
from ...models import BudgetCategory, Debt, Deposit, Event, SavingsGoal, Snapshot
from ...pdf import build_pdf, safe_filename
from ...security.passwords import hash_password, password_problems, verify_password
from ...services import demo
from ...services.money import CURRENCIES, symbol
from ...services.planning import (
    DEBT_KINDS,
    LIMITS,
    count,
    debts_of,
    event_summary,
    events_of,
    goal_status,
    goals_of,
    owned,
    plans,
    snapshots_of,
)
from ...services.validate import FormError, a_date, choice, money, percent, text
from ..core import DbDep, UserDep, flash, login_session, render

router = APIRouter()
ZERO = Decimal("0")
STATUS_LABELS = {"reached": "Goal reached", "on_track": "On track", "behind": "Behind", "no_deposits": "No deposits yet",
                 "overdue": "Past target date"}


def _go(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)


def _404(obj):
    if obj is None:
        raise HTTPException(status_code=404)
    return obj


def _strategy(user) -> str:
    return "snowball" if user.strategy == "snowball" else "avalanche"


def _goal_cards(goals, today):
    return [{"goal": g, "s": goal_status(g, today), "label": STATUS_LABELS[goal_status(g, today).status]} for g in goals]


# ---------------------------------------------------------------- dashboard
@router.get("/dashboard")
def dashboard(request: Request, db: DbDep, user: UserDep):
    today = date.today()
    debts, goals, events = debts_of(db, user), goals_of(db, user), events_of(db, user)
    pl = plans(db, user, debts)
    chosen = _strategy(user)
    plan, alt = pl[chosen], pl["avalanche" if chosen == "snowball" else "snowball"]
    total_debt = sum((Decimal(d.balance) for d in debts), ZERO)
    saved = sum((Decimal(g.current_saved) for g in goals), ZERO)
    target = sum((Decimal(g.target_amount) for g in goals), ZERO)
    cards = _goal_cards(goals, today)
    event = next((e for e in events if e.event_date >= today), events[0] if events else None)
    ev = event_summary(event) if event else None
    steps = []
    cur = user.currency
    if not debts:
        steps.append(("Add your debts", "List each card or loan with its balance, APR and minimum payment.", "/debts"))
    else:
        target_debt = plan.payoff_order[0]["name"] if plan.payoff_order else None
        if target_debt and Decimal(user.extra_payment) > 0:
            steps.append((f"Put your extra payment on {target_debt}",
                          f"Pay the minimums on everything else and send the extra to {target_debt} "
                          f"({chosen.title()}).", "/plan"))
        if not Decimal(user.extra_payment):
            steps.append(("Set an extra monthly payment", "Even a small extra amount cuts months and interest.", "/debts"))
    for c in cards:
        if c["s"].status in ("behind", "no_deposits"):
            steps.append((f"Save {symbol(cur)}{c['s'].required_monthly:,.2f} a month for {c['goal'].name}",
                          "That is the amount needed to reach the target date.", f"/goals/{c['goal'].id}"))
    if not goals:
        steps.append(("Create a savings goal", "Pick a target amount and date, the app works out the monthly amount.", "/goals"))
    if ev:
        for c in ev["over_cats"][:2]:
            over = Decimal(c.actual) - Decimal(c.planned)
            steps.append((f"{c.name} is over budget", f"Actual spend is {symbol(cur)}{over:,.2f} above plan.",
                          f"/events/{event.id}"))
    snaps = snapshots_of(db, user)
    if not snaps or (today - snaps[-1].snap_date).days > 30:
        steps.append(("Log this month's progress", "Record your real balances to track progress over time.", "/charts#snapshot"))
    # Always show 4 helpful steps: keep the most relevant alerts, then fill with useful actions.
    fillers = []
    if debts:
        fillers.append(("Compare Snowball vs Avalanche", "See which payoff method saves you more interest and time.", "/plan"))
    if not Decimal(user.extra_payment) and debts and not any(t[0] == "Set an extra monthly payment" for t in steps):
        fillers.append(("Set an extra monthly payment", "Even a small extra amount cuts months and interest.", "/debts"))
    if not any(t[2] == "/charts#snapshot" for t in steps):
        fillers.append(("Log this month's progress", "Record your real balances to track progress over time.",
                   "/charts#snapshot"))
    fillers.append(("Download a dated backup", "Keep a copy of your plan so you can restore it any time.", "/settings#backup"))
    fillers.append(("Export your plan as PDF", "Print or share your full payoff, savings and budget plan.", "/export.pdf"))
    fillers.append(("Review your debts", "Update balances and minimum payments after each payment.", "/debts"))
    for item in fillers:
        if len(steps) >= 4:
            break
        if item[0] not in {t[0] for t in steps}:
            steps.append(item)
    steps = steps[:4]
    if snaps and Decimal(snaps[0].total_debt) > 0:
        start_debt = Decimal(snaps[0].total_debt)
        paid_so_far = max(ZERO, start_debt - total_debt)
        payoff_pct = int(min(Decimal(100), paid_so_far / start_debt * 100))
    else:
        paid_so_far, payoff_pct = ZERO, 0
    has_snaps = bool(snaps)
    wedding_goal = next((g for g in goals if "wedding" in g.name.lower()), None) or (goals[0] if goals else None)
    if event:
        target_label, target_date = "Target Date", event.event_date
    elif wedding_goal:
        target_label, target_date = "Target Date", wedding_goal.target_date
    else:
        target_label, target_date = "Debt-free Date", plan.debt_free_date
    goal_target = Decimal(wedding_goal.target_amount) if wedding_goal else ZERO
    goal_saved = Decimal(wedding_goal.current_saved) if wedding_goal else ZERO
    goal_pct = int(min(Decimal(100), goal_saved / goal_target * 100)) if goal_target > 0 else 0
    paid_amount = paid_so_far if has_snaps else saved
    paid_label = "Paid" if has_snaps else "Saved"
    fin_is_actual = has_snaps and len(snaps) > 1
    if fin_is_actual:
        fin = {"labels": [x.snap_date.strftime("%b %Y") for x in snaps], "debt": [float(x.total_debt) for x in snaps],
               "saved": [float(x.total_saved) for x in snaps], "symbol": symbol(cur), "actual": True}
    else:
        n = max(len(pl["snowball"].balances), len(pl[chosen].balances))
        base_saved = float(saved)
        monthly_save = sum(float(goal_status(g).required_monthly) for g in goals)
        proj = [float(b) for b in pl[chosen].balances]
        fin = {"labels": [add_months(today, i).strftime("%b %y") for i in range(n)],
               "debt": proj + [0.0] * (n - len(proj)),
               "saved": [round(min(base_saved + monthly_save * i, float(target)) if target > 0
                                else base_saved + monthly_save * i, 2)
                         for i in range(n)],
               "symbol": symbol(cur), "actual": False}
    chart = {"labels": list(range(max(len(pl["snowball"].balances), len(pl["avalanche"].balances)))),
             "snowball": [float(b) for b in pl["snowball"].balances],
             "avalanche": [float(b) for b in pl["avalanche"].balances], "symbol": symbol(cur)}
    return render(request, "dashboard.html", {
        "debts": debts, "plan": plan, "alt": alt, "chosen": chosen, "total_debt": total_debt, "saved": saved,
        "target": target, "saved_pct": int(saved / target * 100) if target > 0 else 0, "cards": cards,
        "event": event, "ev": ev, "days_to_event": (event.event_date - today).days if event else None,
        "steps": steps, "chart": chart, "paid_so_far": paid_so_far, "payoff_pct": payoff_pct,
        "has_snaps": has_snaps, "fin": fin, "fin_is_actual": fin_is_actual,
        "debts_left": sum(1 for d in debts if Decimal(d.balance) > 0),
        "target_label": target_label, "target_date": target_date, "wedding_goal": wedding_goal,
        "goal_target": goal_target, "goal_saved": goal_saved, "goal_pct": goal_pct,
        "paid_amount": paid_amount, "paid_label": paid_label}, user=user)


# ---------------------------------------------------------------- debts
def _debt_from_form(form) -> dict:
    return {"name": text(form.get("name"), "Name", 80), "kind": choice(form.get("kind"), DEBT_KINDS, "other"),
            "balance": money(form.get("balance"), "Balance", Decimal("0.01"), Decimal("100000000")),
            "apr": percent(form.get("apr"), "APR", Decimal("100")),
            "min_payment": money(form.get("min_payment"), "Minimum payment", Decimal("0"), Decimal("10000000"))}


@router.get("/debts")
def debts_page(request: Request, db: DbDep, user: UserDep):
    debts = debts_of(db, user)
    total = sum((Decimal(d.balance) for d in debts), ZERO)
    mins = sum((Decimal(d.min_payment) for d in debts), ZERO)
    interest = sum((Decimal(d.balance) * Decimal(d.apr) / 1200 for d in debts), ZERO)
    pl = plans(db, user, debts)
    return render(request, "debts.html", {"debts": debts, "kinds": DEBT_KINDS, "total": total, "mins": mins,
                                          "interest": interest, "pl": pl, "chosen": _strategy(user)}, user=user)


@router.post("/debts")
async def add_debt(request: Request, db: DbDep, user: UserDep):
    form = await request.form()
    try:
        if count(db, Debt, user) >= LIMITS["debts"]:
            raise FormError(f"You can track up to {LIMITS['debts']} debts.")
        db.add(Debt(user_id=user.id, **_debt_from_form(form)))
        db.commit()
        flash(request, "Debt added.")
    except FormError as e:
        flash(request, str(e), "error")
    return _go("/debts")


@router.get("/debts/{debt_id}/edit")
def edit_debt_page(debt_id: int, request: Request, db: DbDep, user: UserDep):
    debt = _404(owned(db, Debt, debt_id, user))
    return render(request, "debt_edit.html", {"debt": debt, "kinds": DEBT_KINDS}, user=user)


@router.post("/debts/{debt_id}/edit")
async def edit_debt(debt_id: int, request: Request, db: DbDep, user: UserDep):
    debt = _404(owned(db, Debt, debt_id, user))
    form = await request.form()
    try:
        for k, v in _debt_from_form(form).items():
            setattr(debt, k, v)
        db.commit()
        flash(request, "Debt updated.")
        return _go("/debts")
    except FormError as e:
        flash(request, str(e), "error")
        return _go(f"/debts/{debt_id}/edit")


@router.post("/debts/{debt_id}/delete")
def delete_debt(debt_id: int, request: Request, db: DbDep, user: UserDep):
    db.delete(_404(owned(db, Debt, debt_id, user)))
    db.commit()
    flash(request, "Debt deleted.")
    return _go("/debts")


@router.post("/debts/extra")
async def set_extra(request: Request, db: DbDep, user: UserDep):
    form = await request.form()
    try:
        user.extra_payment = money(form.get("extra_payment"), "Extra monthly payment", ZERO, Decimal("10000000"))
        db.commit()
        flash(request, "Extra monthly payment saved.")
    except FormError as e:
        flash(request, str(e), "error")
    return _go(str(form.get("next")) if form.get("next") in ("/plan", "/debts") else "/debts")


# ---------------------------------------------------------------- payoff plan
@router.get("/plan")
def plan_page(request: Request, db: DbDep, user: UserDep, method: str = "", view: str = ""):
    debts = debts_of(db, user)
    pl = plans(db, user, debts)
    method = method if method in ("snowball", "avalanche") else _strategy(user)
    best = "avalanche" if pl["avalanche"].total_interest <= pl["snowball"].total_interest else "snowball"
    shown = pl[method]
    rows = shown.rows if view == "all" else shown.rows[:24]
    return render(request, "plan.html", {"debts": debts, "pl": pl, "method": method, "best": best, "rows": rows,
                                         "all_rows": view == "all", "shown": shown}, user=user)


@router.post("/plan/strategy")
async def set_strategy(request: Request, db: DbDep, user: UserDep):
    form = await request.form()
    user.strategy = choice(form.get("strategy"), ("snowball", "avalanche"), "avalanche")
    db.commit()
    flash(request, f"{user.strategy.title()} is now your chosen strategy.")
    return _go("/debts" if form.get("next") == "/debts" else "/plan")


# ---------------------------------------------------------------- savings goals
def _goal_from_form(form) -> dict:
    return {"name": text(form.get("name"), "Goal name", 80),
            "target_amount": money(form.get("target_amount"), "Target amount", Decimal("1"), Decimal("100000000")),
            "target_date": a_date(form.get("target_date"), "Target date", date(2000, 1, 1), date(2100, 12, 31))}


@router.get("/goals")
def goals_page(request: Request, db: DbDep, user: UserDep):
    return render(request, "goals.html", {"cards": _goal_cards(goals_of(db, user), date.today()),
                                          "default_date": (date.today() + timedelta(days=365)).isoformat()}, user=user)


@router.post("/goals")
async def add_goal(request: Request, db: DbDep, user: UserDep):
    form = await request.form()
    try:
        if count(db, SavingsGoal, user) >= LIMITS["goals"]:
            raise FormError(f"You can have up to {LIMITS['goals']} goals.")
        data = _goal_from_form(form)
        data["current_saved"] = money(form.get("current_saved"), "Already saved", ZERO, Decimal("100000000"))
        goal = SavingsGoal(user_id=user.id, **data)
        db.add(goal)
        db.commit()
        flash(request, "Savings goal created.")
        return _go(f"/goals/{goal.id}")
    except FormError as e:
        flash(request, str(e), "error")
        return _go("/goals")


@router.get("/goals/{goal_id}")
def goal_detail(goal_id: int, request: Request, db: DbDep, user: UserDep):
    goal = _404(owned(db, SavingsGoal, goal_id, user))
    s = goal_status(goal)
    return render(request, "goal_detail.html", {"goal": goal, "s": s, "label": STATUS_LABELS[s.status],
                                                "today": date.today().isoformat()}, user=user)


@router.post("/goals/{goal_id}/edit")
async def edit_goal(goal_id: int, request: Request, db: DbDep, user: UserDep):
    goal = _404(owned(db, SavingsGoal, goal_id, user))
    form = await request.form()
    try:
        for k, v in _goal_from_form(form).items():
            setattr(goal, k, v)
        goal.current_saved = money(form.get("current_saved"), "Saved so far", ZERO, Decimal("100000000"))
        db.commit()
        flash(request, "Goal updated.")
    except FormError as e:
        flash(request, str(e), "error")
    return _go(f"/goals/{goal_id}")


@router.post("/goals/{goal_id}/delete")
def delete_goal(goal_id: int, request: Request, db: DbDep, user: UserDep):
    db.delete(_404(owned(db, SavingsGoal, goal_id, user)))
    db.commit()
    flash(request, "Goal deleted.")
    return _go("/goals")


@router.post("/goals/{goal_id}/deposits")
async def add_deposit(goal_id: int, request: Request, db: DbDep, user: UserDep):
    goal = _404(owned(db, SavingsGoal, goal_id, user))
    form = await request.form()
    try:
        if count(db, Deposit, user, goal_id=goal.id) >= LIMITS["deposits"]:
            raise FormError("This goal has reached the deposit limit.")
        amount = money(form.get("amount"), "Amount", Decimal("0.01"), Decimal("10000000"))
        when = a_date(form.get("deposit_date"), "Date", date(2000, 1, 1), date.today() + timedelta(days=1))
        note = text(form.get("note"), "Note", 120, required=False)
        db.add(Deposit(user_id=user.id, goal_id=goal.id, amount=amount, deposit_date=when, note=note))
        goal.current_saved = Decimal(goal.current_saved) + amount
        db.commit()
        flash(request, "Deposit recorded.")
    except FormError as e:
        flash(request, str(e), "error")
    return _go(f"/goals/{goal_id}")


@router.post("/deposits/{deposit_id}/delete")
def delete_deposit(deposit_id: int, request: Request, db: DbDep, user: UserDep):
    dep = _404(owned(db, Deposit, deposit_id, user))
    goal = _404(owned(db, SavingsGoal, dep.goal_id, user))
    goal.current_saved = max(ZERO, Decimal(goal.current_saved) - Decimal(dep.amount))
    gid = goal.id
    db.delete(dep)
    db.commit()
    flash(request, "Deposit removed.")
    return _go(f"/goals/{gid}")


# ---------------------------------------------------------------- events / wedding budget
def _event_from_form(form, db, user) -> dict:
    goal_raw = str(form.get("goal_id") or "")
    goal_id = None
    if goal_raw.isdigit():
        goal = owned(db, SavingsGoal, int(goal_raw), user)
        if goal is None:
            raise FormError("Choose one of your savings goals.")
        goal_id = goal.id
    return {"name": text(form.get("name"), "Event name", 80),
            "event_date": a_date(form.get("event_date"), "Event date"),
            "total_budget": money(form.get("total_budget"), "Total budget", ZERO, Decimal("100000000")),
            "goal_id": goal_id}


@router.get("/events")
def events_page(request: Request, db: DbDep, user: UserDep):
    events = events_of(db, user)
    if len(events) == 1 and request.query_params.get("list") != "1":
        return _go(f"/events/{events[0].id}")
    return render(request, "events.html", {"items": [(e, event_summary(e)) for e in events], "goals": goals_of(db, user),
                                           "default_date": (date.today() + timedelta(days=365)).isoformat()}, user=user)


@router.post("/events")
async def add_event(request: Request, db: DbDep, user: UserDep):
    form = await request.form()
    try:
        if count(db, Event, user) >= LIMITS["events"]:
            raise FormError(f"You can have up to {LIMITS['events']} events.")
        event = Event(user_id=user.id, **_event_from_form(form, db, user))
        db.add(event)
        db.flush()
        if form.get("preset") != "none":
            for i, name in enumerate(demo.DEFAULT_CATEGORIES):
                db.add(BudgetCategory(user_id=user.id, event_id=event.id, name=name, sort=i))
        db.commit()
        flash(request, "Event created. Fill in planned amounts for each category.")
        return _go(f"/events/{event.id}")
    except FormError as e:
        flash(request, str(e), "error")
        return _go("/events?list=1")


@router.get("/events/{event_id}")
def event_detail(event_id: int, request: Request, db: DbDep, user: UserDep):
    event = _404(owned(db, Event, event_id, user))
    goal = owned(db, SavingsGoal, event.goal_id, user) if event.goal_id else None
    use_actual = any(Decimal(c.actual) > 0 for c in event.categories)
    chart = {"labels": [c.name for c in event.categories],
             "planned": [float(c.actual if use_actual else c.planned) for c in event.categories],
             "actual": [float(c.actual) for c in event.categories], "symbol": symbol(user.currency)}
    return render(request, "event_detail.html", {
        "event": event, "s": event_summary(event), "goal": goal, "gs": goal_status(goal) if goal else None,
        "goals": goals_of(db, user), "chart": chart, "days": (event.event_date - date.today()).days}, user=user)


@router.post("/events/{event_id}/edit")
async def edit_event(event_id: int, request: Request, db: DbDep, user: UserDep):
    event = _404(owned(db, Event, event_id, user))
    form = await request.form()
    try:
        for k, v in _event_from_form(form, db, user).items():
            setattr(event, k, v)
        db.commit()
        flash(request, "Event updated.")
    except FormError as e:
        flash(request, str(e), "error")
    return _go(f"/events/{event_id}")


@router.post("/events/{event_id}/delete")
def delete_event(event_id: int, request: Request, db: DbDep, user: UserDep):
    db.delete(_404(owned(db, Event, event_id, user)))
    db.commit()
    flash(request, "Event deleted.")
    return _go("/events?list=1")


def _cat_from_form(form) -> dict:
    return {"name": text(form.get("name"), "Category name", 60),
            "planned": money(form.get("planned"), "Planned", ZERO, Decimal("100000000")),
            "actual": money(form.get("actual"), "Actual", ZERO, Decimal("100000000"))}


@router.post("/events/{event_id}/categories")
async def add_category(event_id: int, request: Request, db: DbDep, user: UserDep):
    event = _404(owned(db, Event, event_id, user))
    form = await request.form()
    try:
        if count(db, BudgetCategory, user, event_id=event.id) >= LIMITS["categories"]:
            raise FormError(f"An event can have up to {LIMITS['categories']} categories.")
        db.add(BudgetCategory(user_id=user.id, event_id=event.id, sort=len(event.categories), **_cat_from_form(form)))
        db.commit()
        flash(request, "Category added.")
    except FormError as e:
        flash(request, str(e), "error")
    return _go(f"/events/{event_id}#categories")


@router.post("/categories/{cat_id}/edit")
async def edit_category(cat_id: int, request: Request, db: DbDep, user: UserDep):
    cat = _404(owned(db, BudgetCategory, cat_id, user))
    form = await request.form()
    try:
        for k, v in _cat_from_form(form).items():
            setattr(cat, k, v)
        db.commit()
        flash(request, f"{cat.name} saved.")
    except FormError as e:
        flash(request, str(e), "error")
    return _go(f"/events/{cat.event_id}#categories")


@router.post("/categories/{cat_id}/delete")
def delete_category(cat_id: int, request: Request, db: DbDep, user: UserDep):
    cat = _404(owned(db, BudgetCategory, cat_id, user))
    eid = cat.event_id
    db.delete(cat)
    db.commit()
    flash(request, "Category deleted.")
    return _go(f"/events/{eid}#categories")


# ---------------------------------------------------------------- charts & progress snapshots
@router.get("/charts")
def charts_page(request: Request, db: DbDep, user: UserDep):
    debts, goals, events = debts_of(db, user), goals_of(db, user), events_of(db, user)
    pl = plans(db, user, debts)
    snaps = snapshots_of(db, user)
    length = max(len(pl["snowball"].balances), len(pl["avalanche"].balances))
    event = events[0] if events else None
    data = {
        "symbol": symbol(user.currency),
        "projection": {"labels": list(range(length)), "snowball": [float(b) for b in pl["snowball"].balances],
                       "avalanche": [float(b) for b in pl["avalanche"].balances]},
        "savings": {"labels": [g.name for g in goals], "saved": [float(g.current_saved) for g in goals],
                    "remaining": [float(max(ZERO, Decimal(g.target_amount) - Decimal(g.current_saved))) for g in goals]},
        "budget": {"labels": [c.name for c in event.categories] if event else [],
                   "planned": [float(c.planned) for c in event.categories] if event else []},
        "snapshots": {"labels": [s.snap_date.isoformat() for s in snaps], "debt": [float(s.total_debt) for s in snaps],
                      "saved": [float(s.total_saved) for s in snaps]},
    }
    total_debt = sum((Decimal(d.balance) for d in debts), ZERO)
    saved = sum((Decimal(g.current_saved) for g in goals), ZERO)
    target = sum((Decimal(g.target_amount) for g in goals), ZERO)
    return render(request, "charts.html", {"data": data, "snaps": list(reversed(snaps)), "event": event,
                                           "plan": pl[_strategy(user)], "chosen": _strategy(user), "goals": goals,
                                           "target": target, "ev": event_summary(event) if event else None,
                                           "total_debt": total_debt, "saved": saved, "today": date.today().isoformat()},
                  user=user)


@router.post("/snapshots")
async def add_snapshot(request: Request, db: DbDep, user: UserDep):
    form = await request.form()
    try:
        if count(db, Snapshot, user) >= LIMITS["snapshots"]:
            raise FormError("Snapshot limit reached. Delete old snapshots first.")
        db.add(Snapshot(user_id=user.id,
                        snap_date=a_date(form.get("snap_date"), "Date", date(2000, 1, 1), date.today() + timedelta(days=1)),
                        total_debt=money(form.get("total_debt"), "Total debt"),
                        total_saved=money(form.get("total_saved"), "Total saved"),
                        payment_made=money(form.get("payment_made"), "Payments made"),
                        note=text(form.get("note"), "Note", 120, required=False)))
        db.commit()
        flash(request, "Progress snapshot saved.")
    except FormError as e:
        flash(request, str(e), "error")
    return _go("/charts#snapshot")


@router.post("/snapshots/{snap_id}/delete")
def delete_snapshot(snap_id: int, request: Request, db: DbDep, user: UserDep):
    db.delete(_404(owned(db, Snapshot, snap_id, user)))
    db.commit()
    flash(request, "Snapshot deleted.")
    return _go("/charts#snapshot")


# ---------------------------------------------------------------- PDF export
@router.get("/export.pdf")
def export_pdf(db: DbDep, user: UserDep):
    today = date.today()
    debts = debts_of(db, user)
    data = build_pdf(user, debts, plans(db, user, debts), goals_of(db, user), events_of(db, user), today)
    name = safe_filename(user.username, today)
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})


# ---------------------------------------------------------------- settings & password
@router.get("/settings")
def settings_page(request: Request, user: UserDep):
    return render(request, "settings.html", {"currencies": CURRENCIES}, user=user)


@router.post("/settings")
async def save_settings(request: Request, db: DbDep, user: UserDep):
    form = await request.form()
    try:
        user.display_name = text(form.get("display_name"), "Display name", 80)
        user.currency = choice(form.get("currency"), CURRENCIES, "USD")
        user.strategy = choice(form.get("strategy"), ("snowball", "avalanche"), "avalanche")
        if "plan_title" in form:
            user.plan_title = text(form.get("plan_title"), "PDF plan title", 80, required=False)[:80] or "My Plan"
        db.commit()
        flash(request, "Settings saved.")
    except FormError as e:
        flash(request, str(e), "error")
    return _go("/settings")


@router.post("/settings/reset-demo")
def reset_demo(request: Request, db: DbDep, user: UserDep):
    if not user.is_demo:
        raise HTTPException(status_code=404)
    demo.clear_user_data(db, user)
    demo.seed_user_data(db, user)
    db.commit()
    flash(request, "Demo data has been reset.")
    return _go("/dashboard")


@router.get("/account/password")
def password_page(request: Request, user: UserDep):
    return render(request, "password.html", {}, user=user)


@router.post("/account/password")
async def change_password(request: Request, db: DbDep, user: UserDep):
    form = await request.form()
    if user.is_demo:
        flash(request, "Password changes are turned off for demo accounts.", "warn")
        return _go("/account/password")
    current, new, confirm = (str(form.get(k) or "")[:200] for k in ("current", "new", "confirm"))
    error = None
    if not verify_password(user.password_hash, current):
        error = "Your current password is wrong."
    elif new != confirm:
        error = "The new passwords do not match."
    else:
        problems = password_problems(new, user.username)
        if problems:
            error = " ".join(problems)
    if error:
        return render(request, "password.html", {"error": error}, status_code=400, user=user)
    user.password_hash = hash_password(new)
    db.commit()
    login_session(request, user)
    flash(request, "Password changed. Other devices have been signed out.")
    return _go("/settings")
