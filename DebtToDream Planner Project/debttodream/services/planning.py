# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Glue between the database and the calculation engine."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import calc
from ..models import BudgetCategory, Debt, Deposit, Event, SavingsGoal, Snapshot, User

DEBT_KINDS = {"credit_card": "Credit card", "car_loan": "Car loan", "student_loan": "Student loan",
              "personal_loan": "Personal loan", "mortgage": "Mortgage", "medical": "Medical",
              "bnpl": "Buy now, pay later", "other": "Other"}
LIMITS = {"debts": 50, "goals": 30, "events": 20, "categories": 40, "deposits": 600, "snapshots": 600}


def debts_of(db: Session, user: User) -> list[Debt]:
    return list(db.scalars(select(Debt).where(Debt.user_id == user.id).order_by(Debt.id)))


def goals_of(db: Session, user: User) -> list[SavingsGoal]:
    return list(db.scalars(select(SavingsGoal).where(SavingsGoal.user_id == user.id).order_by(SavingsGoal.target_date)))


def events_of(db: Session, user: User) -> list[Event]:
    return list(db.scalars(select(Event).where(Event.user_id == user.id).order_by(Event.event_date)))


def snapshots_of(db: Session, user: User) -> list[Snapshot]:
    return list(db.scalars(select(Snapshot).where(Snapshot.user_id == user.id).order_by(Snapshot.snap_date)))


def owned(db: Session, model, obj_id: int, user: User):
    """Fetch a row only if it belongs to the user; None otherwise (callers return 404)."""
    return db.scalar(select(model).where(model.id == obj_id, model.user_id == user.id))


def plans(db: Session, user: User, debts: list[Debt] | None = None) -> dict[str, calc.PlanResult]:
    debts = debts if debts is not None else debts_of(db, user)
    items = [calc.DebtIn(d.id, d.name, Decimal(d.balance), Decimal(d.apr), Decimal(d.min_payment)) for d in debts]
    return calc.compare(items, Decimal(user.extra_payment or 0))


def goal_status(goal: SavingsGoal, today: date | None = None) -> calc.GoalStatus:
    deps = [(d.deposit_date, Decimal(d.amount)) for d in goal.deposits]
    return calc.goal_status(Decimal(goal.target_amount), Decimal(goal.current_saved), goal.target_date, deps, today)


def event_summary(event: Event) -> dict:
    planned = sum((Decimal(c.planned) for c in event.categories), Decimal("0"))
    actual = sum((Decimal(c.actual) for c in event.categories), Decimal("0"))
    total = Decimal(event.total_budget)
    over_cats = [c for c in event.categories if Decimal(c.actual) > Decimal(c.planned) and Decimal(c.planned) > 0]
    return {"planned": planned, "actual": actual, "total": total, "remaining": total - actual,
            "unallocated": total - planned, "over_total": actual > total, "planned_over": planned > total,
            "over_cats": over_cats,
            "percent": int(min(Decimal(100), actual / total * 100)) if total > 0 else 0}


def count(db: Session, model, user: User, **filters) -> int:
    from sqlalchemy import func
    stmt = select(func.count()).select_from(model).where(model.user_id == user.id)
    for k, v in filters.items():
        stmt = stmt.where(getattr(model, k) == v)
    return int(db.scalar(stmt) or 0)


__all__ = ["BudgetCategory", "Deposit", "DEBT_KINDS", "LIMITS"]
