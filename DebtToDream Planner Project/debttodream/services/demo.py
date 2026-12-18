# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Demo mode: shared demo accounts, per-visitor sandboxes and realistic sample data."""
from __future__ import annotations

import secrets
from datetime import date, datetime, timedelta
from decimal import Decimal as D

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..calc import add_months
from ..config import Settings
from ..models import BudgetCategory, Debt, Deposit, Event, SavingsGoal, Snapshot, User, utcnow
from ..security.passwords import hash_password, unusable_hash

DEFAULT_CATEGORIES = ["Venue", "Catering", "Attire", "Photography/Video", "Flowers & Decor",
                      "Music/Entertainment", "Rings", "Invitations", "Transport", "Other"]
SANDBOX_HOURS = 12


def _pw(settings: Settings) -> str:
    return hash_password(settings.demo_password) if settings.demo_password else unusable_hash()


def ensure_demo_accounts(db: Session, settings: Settings) -> None:
    for username, name, admin in (("demo", "Emma Carter", False), ("demoadmin", "Alex Morgan", True)):
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            user = User(username=username, display_name=name, is_admin=admin, is_demo=True, password_hash=_pw(settings))
            db.add(user)
            db.flush()
            seed_user_data(db, user)
        else:
            user.password_hash = _pw(settings)
            user.is_active, user.is_demo = True, True
    db.commit()


def clear_user_data(db: Session, user: User) -> None:
    for model in (BudgetCategory, Deposit, Snapshot):
        db.execute(delete(model).where(model.user_id == user.id))
    db.execute(delete(Event).where(Event.user_id == user.id))
    db.execute(delete(SavingsGoal).where(SavingsGoal.user_id == user.id))
    db.execute(delete(Debt).where(Debt.user_id == user.id))
    db.flush()


def seed_user_data(db: Session, user: User, today: date | None = None) -> None:
    today = today or date.today()
    user.currency, user.strategy, user.extra_payment = "USD", "avalanche", D("300")
    for name, kind, bal, apr, mn in (
        ("Visa Credit Card", "credit_card", "6850", "24.99", "205"),
        ("Car Loan - Honda Civic", "car_loan", "14200", "6.90", "389"),
        ("Student Loan", "student_loan", "22500", "5.50", "255"),
        ("Personal Loan", "personal_loan", "4300", "11.50", "160"),
    ):
        db.add(Debt(user_id=user.id, name=name, kind=kind, balance=D(bal), apr=D(apr), min_payment=D(mn)))
    created = datetime.combine(add_months(today, -6), datetime.min.time())
    wedding = SavingsGoal(user_id=user.id, name="Wedding Fund", target_amount=D("26000"),
                          target_date=add_months(today, 14).replace(day=12), current_saved=D("0"), created_at=created)
    emergency = SavingsGoal(user_id=user.id, name="Emergency Fund", target_amount=D("10000"),
                            target_date=add_months(today, 18), current_saved=D("0"), created_at=created)
    db.add_all([wedding, emergency])
    db.flush()
    start_saved = {wedding.id: D("4200"), emergency.id: D("2500")}
    monthly = {wedding.id: [D("1450"), D("1500"), D("1450"), D("1600"), D("1500"), D("1550")],
               emergency.id: [D("250"), D("300"), D("250"), D("200"), D("300"), D("250")]}
    for goal in (wedding, emergency):
        total = start_saved[goal.id]
        for i, amount in enumerate(monthly[goal.id]):
            d = add_months(today, i - 5).replace(day=3)
            if d > today:
                d = today
            db.add(Deposit(user_id=user.id, goal_id=goal.id, amount=amount, deposit_date=d, note="Monthly transfer"))
            total += amount
        goal.current_saved = total
    event = Event(user_id=user.id, name="Emma & Liam's Wedding", event_date=wedding.target_date,
                  total_budget=D("26000"), goal_id=wedding.id)
    db.add(event)
    db.flush()
    figures = [("8500", "8500"), ("6800", "2400"), ("2600", "2950"), ("2800", "1000"), ("1500", "0"),
               ("1400", "500"), ("1200", "1350"), ("400", "420"), ("500", "0"), ("300", "120")]
    for i, (name, (planned, actual)) in enumerate(zip(DEFAULT_CATEGORIES, figures, strict=True)):
        db.add(BudgetCategory(user_id=user.id, event_id=event.id, name=name, planned=D(planned), actual=D(actual), sort=i))
    debt_now, saved_now = D("47850"), D("16550")
    for i in range(6, 0, -1):
        db.add(Snapshot(user_id=user.id, snap_date=add_months(today, -i).replace(day=28),
                        total_debt=debt_now + D(i * 1180), total_saved=saved_now - D(i * 1790),
                        payment_made=D("1309"), note="Monthly check-in"))
    db.flush()


def create_sandbox(db: Session) -> User:
    cleanup_sandboxes(db)
    user = User(username="demo-" + secrets.token_hex(4), display_name="Emma Carter", is_demo=True,
                password_hash=unusable_hash())
    db.add(user)
    db.flush()
    seed_user_data(db, user)
    db.commit()
    return user


def cleanup_sandboxes(db: Session) -> None:
    cutoff = utcnow() - timedelta(hours=SANDBOX_HOURS)
    old = db.scalars(select(User).where(User.username.like("demo-%"), User.is_demo.is_(True), User.created_at < cutoff))
    for user in list(old):
        clear_user_data(db, user)
        db.delete(user)
    db.commit()
