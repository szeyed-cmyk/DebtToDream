# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Backup download/import: per-user JSON backups and the admin SQLite database backup."""
from __future__ import annotations

import os
import sqlite3
import tempfile
from datetime import date
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from ...db import engine
from ...security import ratelimit
from ...services import backup
from ...services.validate import FormError
from ..core import AdminDep, DbDep, UserDep, client_ip, flash, render

router = APIRouter()


@router.get("/settings/backup")
def download_backup(db: DbDep, user: UserDep):
    data = backup.export_user(db, user)
    name = f"debttodream-backup-{date.today().isoformat()}.json"
    return Response(data, media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})


@router.post("/settings/backup/import")
async def import_backup(request: Request, db: DbDep, user: UserDep):
    if user.is_demo:
        flash(request, "Importing a backup is turned off for demo accounts.", "warn")
        return RedirectResponse("/settings", status_code=303)
    if ratelimit.import_ip.blocked(client_ip(request)):
        raise HTTPException(status_code=429, detail="Too many imports. Please wait 15 minutes and try again.")
    ratelimit.import_ip.hit(client_ip(request))
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > backup.MAX_BYTES + 65536:
        flash(request, "The backup file is larger than 2 MB.", "error")
        return RedirectResponse("/settings", status_code=303)
    form = await request.form()
    upload = form.get("backup_file")
    try:
        if not isinstance(upload, UploadFile) or not upload.filename:
            raise FormError("Choose a backup file to import.")
        if not upload.filename.lower().endswith(".json"):
            raise FormError("Please choose a .json backup file downloaded from this app.")
        raw = await upload.read(backup.MAX_BYTES + 1)
        data = backup.parse(raw)
        backup.restore(db, user, data)
        db.commit()
    except FormError as e:
        db.rollback()
        flash(request, str(e), "error")
        return RedirectResponse("/settings", status_code=303)
    except Exception:  # noqa: BLE001 - never leave a half-restored account
        db.rollback()
        flash(request, "The backup could not be imported. Your data was not changed.", "error")
        return RedirectResponse("/settings", status_code=303)
    flash(request, "Backup imported. Your debts, goals, budgets and snapshots have been restored.")
    return RedirectResponse("/dashboard", status_code=303)


def is_sqlite() -> bool:
    return engine.dialect.name == "sqlite"


def _sqlite_copy() -> str:
    fd, path = tempfile.mkstemp(prefix="dtd-backup-", suffix=".db")
    os.close(fd)
    src = engine.raw_connection()
    try:
        dst = sqlite3.connect(path)
        try:
            src.driver_connection.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    return path


def _remove(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


@router.get("/admin/backup-db")
async def admin_db_backup(admin: AdminDep):
    if not is_sqlite() or admin.is_demo:
        raise HTTPException(status_code=404)
    path = await run_in_threadpool(_sqlite_copy)
    data = await run_in_threadpool(Path(path).read_bytes)
    _remove(path)
    name = f"debttodream-db-{date.today().isoformat()}.db"
    return Response(data, media_type="application/vnd.sqlite3",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})


__all__ = ["render"]
