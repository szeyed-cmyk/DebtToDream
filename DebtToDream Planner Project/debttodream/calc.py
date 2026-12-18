# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Pure-Python planning maths: debt payoff (snowball / avalanche) and savings goal pacing.

Monthly interest = balance x APR / 12 (rounded to cents). Every month the full budget
(sum of all minimum payments + extra) is spent: minimums on every open debt first, then the rest
goes to the target debt; when a debt is paid off its minimum "rolls over" automatically because the
total budget stays the same.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
ZERO = Decimal("0")
MAX_MONTHS = 600


def q(value) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def add_months(start: date, months: int) -> date:
    y, m = divmod(start.month - 1 + months, 12)
    return date(start.year + y, m + 1, 1)


def months_between(a: date, b: date) -> int:
    """Whole calendar months from a to b (b later -> positive)."""
    return (b.year - a.year) * 12 + (b.month - a.month)


@dataclass
class DebtIn:
    id: int
    name: str
    balance: Decimal
    apr: Decimal
    min_payment: Decimal


@dataclass
class PlanResult:
    method: str
    months: int
    paid_off: bool
    total_interest: Decimal
    total_paid: Decimal
    debt_free_date: date | None
    monthly_budget: Decimal
    rows: list[dict] = field(default_factory=list)
    payoff_order: list[dict] = field(default_factory=list)
    balances: list[Decimal] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _order(debts: list[DebtIn], method: str) -> list[int]:
    if method == "snowball":
        ranked = sorted(debts, key=lambda d: (d.balance, -d.apr, d.id))
    else:
        ranked = sorted(debts, key=lambda d: (-d.apr, d.balance, d.id))
    return [d.id for d in ranked]


def simulate(debts: list[DebtIn], extra: Decimal, method: str, start: date | None = None,
             max_months: int = MAX_MONTHS) -> PlanResult:
    method = "snowball" if method == "snowball" else "avalanche"
    start = (start or date.today()).replace(day=1)
    extra = max(q(extra), ZERO)
    active = [d for d in debts if d.balance > 0]
    budget = q(sum((d.min_payment for d in active), ZERO) + extra)
    res = PlanResult(method=method, months=0, paid_off=not active, total_interest=ZERO, total_paid=ZERO,
                     debt_free_date=start if not active else None, monthly_budget=budget)
    if not active:
        return res
    for d in active:
        first_interest = q(d.balance * d.apr / Decimal(1200))
        if d.min_payment <= first_interest:
            res.warnings.append(
                f"The minimum payment on {d.name} does not cover its monthly interest ({first_interest}). "
                "On its own it would never be paid off.")
    bal = {d.id: q(d.balance) for d in active}
    by_id = {d.id: d for d in active}
    order = _order(active, method)
    res.balances.append(q(sum(bal.values(), ZERO)))
    month = 0
    while month < max_months and any(b > 0 for b in bal.values()):
        month += 1
        interest_total = ZERO
        for did, b in bal.items():
            if b > 0:
                i = q(b * by_id[did].apr / Decimal(1200))
                bal[did] = b + i
                interest_total += i
        available = budget
        paid_total = ZERO
        per_debt: dict[int, Decimal] = {}
        for did in order:
            if bal[did] > 0:
                pay = min(by_id[did].min_payment, bal[did], available)
                bal[did] -= pay
                available -= pay
                paid_total += pay
                per_debt[did] = per_debt.get(did, ZERO) + pay
        for did in order:
            if available <= 0:
                break
            if bal[did] > 0:
                pay = min(bal[did], available)
                bal[did] -= pay
                available -= pay
                paid_total += pay
                per_debt[did] = per_debt.get(did, ZERO) + pay
        cleared = []
        for did in order:
            if bal[did] <= 0 and not any(p["id"] == did for p in res.payoff_order):
                bal[did] = ZERO
                cleared.append(by_id[did].name)
                res.payoff_order.append({"id": did, "name": by_id[did].name, "month": month,
                                         "date": add_months(start, month)})
        total = q(sum(bal.values(), ZERO))
        res.total_interest += interest_total
        res.total_paid += paid_total
        res.balances.append(total)
        res.rows.append({"month": month, "date": add_months(start, month), "payment": q(paid_total),
                         "interest": q(interest_total), "principal": q(paid_total - interest_total),
                         "balance": total, "cleared": cleared, "per_debt": {k: q(v) for k, v in per_debt.items()}})
        if month >= 24 and res.balances[-1] >= res.balances[-13]:
            res.warnings.append("Your total balance is not going down. Increase your payments to reach debt freedom.")
            break
    res.months = month
    res.paid_off = all(b <= 0 for b in bal.values())
    res.total_interest = q(res.total_interest)
    res.total_paid = q(res.total_paid)
    res.debt_free_date = add_months(start, month) if res.paid_off else None
    if not res.paid_off and month >= max_months:
        res.warnings.append(f"Not paid off within {max_months} months (50 years) at the current payments.")
    return res


def compare(debts: list[DebtIn], extra: Decimal, start: date | None = None) -> dict[str, PlanResult]:
    snow = simulate(debts, extra, "snowball", start)
    aval = simulate(debts, extra, "avalanche", start)
    return {"snowball": snow, "avalanche": aval}


@dataclass
class GoalStatus:
    remaining: Decimal
    months_left: int
    required_monthly: Decimal
    pace: Decimal
    projected_date: date | None
    status: str  # reached | on_track | behind | no_deposits | overdue
    percent: int


def goal_status(target: Decimal, saved: Decimal, target_date: date, deposits: list[tuple[date, Decimal]],
                today: date | None = None) -> GoalStatus:
    today = today or date.today()
    remaining = max(q(target - saved), ZERO)
    percent = int(min(Decimal(100), (saved / target * 100) if target > 0 else Decimal(100)))
    months_left = months_between(today, target_date)
    if target_date.day < today.day and months_left > 0:
        months_left -= 1
    months_left = max(months_left, 0)
    required = q(remaining / max(months_left, 1)) if remaining > 0 else ZERO
    window = [(d, a) for d, a in deposits if 0 <= (today - d).days <= 183]
    pace = ZERO
    if window:
        first = min(d for d, _ in window)
        span = max(1, min(6, months_between(first, today) + 1))
        pace = q(sum((a for _, a in window), ZERO) / span)
    projected = None
    if remaining <= 0:
        status, projected = "reached", today
    elif pace > 0:
        need = int((remaining / pace).to_integral_value(rounding="ROUND_CEILING"))
        projected = add_months(today, need)
        if target_date < today:
            status = "overdue"
        else:
            status = "on_track" if months_between(projected, target_date) >= 0 else "behind"
    else:
        status = "overdue" if target_date < today else "no_deposits"
    return GoalStatus(remaining, months_left, required, pace, projected, status, percent)
