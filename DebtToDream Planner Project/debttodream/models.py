# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""ORM models. Money is stored as NUMERIC(14,2) and handled as Decimal."""
from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

MONEY = Numeric(14, 2, asdecimal=True)


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(80), default="")
    plan_title: Mapped[str] = mapped_column(String(80), default="My Plan", server_default="My Plan")
    password_hash: Mapped[str] = mapped_column(String(255))
    recovery_code_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD")
    strategy: Mapped[str] = mapped_column(String(10), default="avalanche")
    extra_payment: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    debts = relationship("Debt", cascade="all, delete-orphan", passive_deletes=True)
    goals = relationship("SavingsGoal", cascade="all, delete-orphan", passive_deletes=True)
    events = relationship("Event", cascade="all, delete-orphan", passive_deletes=True)
    snapshots = relationship("Snapshot", cascade="all, delete-orphan", passive_deletes=True)




class Debt(Base):
    __tablename__ = "debts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(20), default="other")
    balance: Mapped[Decimal] = mapped_column(MONEY)
    apr: Mapped[Decimal] = mapped_column(Numeric(6, 2, asdecimal=True))
    min_payment: Mapped[Decimal] = mapped_column(MONEY)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class SavingsGoal(Base):
    __tablename__ = "savings_goals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    target_amount: Mapped[Decimal] = mapped_column(MONEY)
    target_date: Mapped[date] = mapped_column(Date)
    current_saved: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    deposits = relationship("Deposit", cascade="all, delete-orphan", passive_deletes=True,
                            order_by="Deposit.deposit_date.desc()")


class Deposit(Base):
    __tablename__ = "deposits"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("savings_goals.id", ondelete="CASCADE"), index=True)
    amount: Mapped[Decimal] = mapped_column(MONEY)
    deposit_date: Mapped[date] = mapped_column(Date)
    note: Mapped[str] = mapped_column(String(120), default="")


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    event_date: Mapped[date] = mapped_column(Date)
    total_budget: Mapped[Decimal] = mapped_column(MONEY)
    goal_id: Mapped[int | None] = mapped_column(ForeignKey("savings_goals.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    categories = relationship("BudgetCategory", cascade="all, delete-orphan", passive_deletes=True,
                              order_by="BudgetCategory.sort, BudgetCategory.id")
    goal = relationship("SavingsGoal")


class BudgetCategory(Base):
    __tablename__ = "budget_categories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(60))
    planned: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    actual: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    sort: Mapped[int] = mapped_column(Integer, default=0)


class Snapshot(Base):
    __tablename__ = "snapshots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    snap_date: Mapped[date] = mapped_column(Date)
    total_debt: Mapped[Decimal] = mapped_column(MONEY)
    total_saved: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    payment_made: Mapped[Decimal] = mapped_column(MONEY, default=Decimal("0"))
    note: Mapped[str] = mapped_column(String(120), default="")
