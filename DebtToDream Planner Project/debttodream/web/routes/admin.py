# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Small admin area: list users and enable / disable accounts."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select

from ...models import Debt, SavingsGoal, User
from ..core import AdminDep, DbDep, flash, render, settings

router = APIRouter(prefix="/admin")


@router.get("")
def admin_home(request: Request, db: DbDep, admin: AdminDep, q: str = ""):
    q = q.strip()[:40]
    stmt = select(User).order_by(User.created_at.desc())
    if settings.demo_mode:
        stmt = stmt.where(~User.username.like("demo-%"))
    if q:
        like = "%" + q.replace("%", "").replace("_", "") + "%"
        stmt = stmt.where((User.username.ilike(like)) | (User.display_name.ilike(like)))
    users = list(db.scalars(stmt.limit(200)))
    debt_counts = dict(db.execute(select(Debt.user_id, func.count()).group_by(Debt.user_id)).all())
    goal_counts = dict(db.execute(select(SavingsGoal.user_id, func.count()).group_by(SavingsGoal.user_id)).all())
    stats = {"users": db.scalar(select(func.count()).select_from(User)) or 0,
             "active": db.scalar(select(func.count()).select_from(User).where(User.is_active.is_(True))) or 0,
             "admins": db.scalar(select(func.count()).select_from(User).where(User.is_admin.is_(True))) or 0}
    from .backup import is_sqlite
    return render(request, "admin.html", {"users": users, "debt_counts": debt_counts, "goal_counts": goal_counts,
                                          "stats": stats, "q": q,
                                          "sqlite_backup": is_sqlite() and not admin.is_demo}, user=admin)


@router.post("/users/{user_id}/toggle")
def toggle_user(user_id: int, request: Request, db: DbDep, admin: AdminDep):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=404)
    if settings.demo_mode and admin.is_demo:
        flash(request, "Enabling and disabling accounts is turned off in the demo.", "warn")
    elif target.id == admin.id:
        flash(request, "You cannot disable your own account.", "warn")
    else:
        target.is_active = not target.is_active
        db.commit()
        flash(request, f"{target.username} is now {'enabled' if target.is_active else 'disabled'}.")
    return RedirectResponse("/admin", status_code=303)
