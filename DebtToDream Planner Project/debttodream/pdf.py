# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""PDF export of the full plan with reportlab (pure Python, no external services)."""
from __future__ import annotations

import io
import re
from datetime import date
from decimal import Decimal
from xml.sax.saxutils import escape  # nosec B406

from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import APP_NAME, DEVELOPER
from .services.money import fmt
from .services.planning import DEBT_KINDS, event_summary, goal_status

BRAND = colors.HexColor("#0F766E")
INK = colors.HexColor("#0F172A")
MUTED = colors.HexColor("#64748B")
PALETTE = ["#0F766E", "#F59E0B", "#6366F1", "#EC4899", "#10B981", "#3B82F6", "#EF4444", "#8B5CF6", "#14B8A6", "#94A3B8"]


def safe_filename(username: str, today: date) -> str:
    base = re.sub(r"[^A-Za-z0-9_-]+", "-", username or "plan").strip("-")[:30] or "plan"
    return f"DebtToDream-plan-{base}-{today.isoformat()}.pdf"


def _styles():
    ss = getSampleStyleSheet()
    return {
        "h1": ParagraphStyle("h1", parent=ss["Title"], textColor=BRAND, fontSize=22, leading=26, alignment=0),
        "h2": ParagraphStyle("h2", parent=ss["Heading2"], textColor=INK, fontSize=14, spaceBefore=10, spaceAfter=6),
        "p": ParagraphStyle("p", parent=ss["BodyText"], fontSize=9.5, leading=13, textColor=INK),
        "small": ParagraphStyle("small", parent=ss["BodyText"], fontSize=8, textColor=MUTED),
        "warn": ParagraphStyle("warn", parent=ss["BodyText"], fontSize=9, textColor=colors.HexColor("#B45309")),
    }


def _table(data, widths, header=True, align_right_from=1):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("FONT", (0, 0), (-1, -1), "Helvetica", 8.5),
        ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("ALIGN", (align_right_from, 0), (-1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, BRAND),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if header:
        style += [("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5), ("TEXTCOLOR", (0, 0), (-1, 0), BRAND)]
    t.setStyle(TableStyle(style))
    return t


def _balance_chart(plans) -> Drawing:
    d = Drawing(170 * mm, 62 * mm)
    lp = LinePlot()
    lp.x, lp.y, lp.width, lp.height = 40, 22, 160 * mm - 40, 48 * mm
    series = []
    for key in ("snowball", "avalanche"):
        bal = plans[key].balances
        step = max(1, len(bal) // 60)
        series.append([(i, float(b)) for i, b in enumerate(bal) if i % step == 0 or i == len(bal) - 1])
    lp.data = series
    lp.lines[0].strokeColor = colors.HexColor("#EA580C")
    lp.lines[0].strokeDashArray = [6, 4]
    lp.lines[1].strokeColor = colors.HexColor("#059669")
    lp.lines[0].strokeWidth = lp.lines[1].strokeWidth = 1.6
    lp.xValueAxis.labels.fontSize = lp.yValueAxis.labels.fontSize = 7
    lp.yValueAxis.valueMin = 0
    lp.yValueAxis.labelTextFormat = lambda v: f"{v / 1000:,.0f}k"
    d.add(lp)
    d.add(String(40, 4, "Months from today", fontSize=7, fillColor=MUTED))
    lg = Legend()
    lg.x, lg.y, lg.fontSize = 120 * mm, 60 * mm, 7.5
    lg.colorNamePairs = [(colors.HexColor("#EA580C"), "Snowball"), (colors.HexColor("#059669"), "Avalanche")]
    lg.alignment = "right"
    lg.columnMaximum = 1
    lg.dx = lg.dy = 6
    d.add(lg)
    return d


def _budget_pie(event) -> Drawing | None:
    cats = [c for c in event.categories if Decimal(c.planned) > 0]
    if not cats:
        return None
    d = Drawing(170 * mm, 55 * mm)
    pie = Pie()
    pie.x, pie.y, pie.width, pie.height = 10, 8, 48 * mm, 48 * mm
    pie.data = [float(c.planned) for c in cats]
    pie.labels = None
    pie.slices.strokeColor = colors.white
    for i in range(len(cats)):
        pie.slices[i].fillColor = colors.HexColor(PALETTE[i % len(PALETTE)])
    d.add(pie)
    lg = Legend()
    lg.x, lg.y, lg.fontSize = 70 * mm, 50 * mm, 7.5
    lg.colorNamePairs = [(colors.HexColor(PALETTE[i % len(PALETTE)]), c.name[:28]) for i, c in enumerate(cats)]
    lg.columnMaximum = 5
    lg.deltax = 80
    d.add(lg)
    return d


def build_pdf(user, debts, plans, goals, events, today: date | None = None) -> bytes:
    today = today or date.today()
    cur = user.currency or "USD"
    plan_title = (getattr(user, "plan_title", None) or "My Plan").strip() or "My Plan"
    m = lambda v: fmt(v, cur, pdf=True)  # noqa: E731
    st = _styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm, title=f"{APP_NAME} - {plan_title}", author=APP_NAME)
    chosen = "snowball" if user.strategy == "snowball" else "avalanche"
    other = "avalanche" if chosen == "snowball" else "snowball"
    plan, alt = plans[chosen], plans[other]
    story = [Paragraph(escape(f"{APP_NAME} - {plan_title}"), st["h1"]),
             Paragraph(escape(f"Prepared for {user.display_name or user.username} on {today:%d %B %Y}"), st["small"]),
             Spacer(1, 6)]
    total_debt = sum((Decimal(d.balance) for d in debts), Decimal("0"))
    saved = sum((Decimal(g.current_saved) for g in goals), Decimal("0"))
    target = sum((Decimal(g.target_amount) for g in goals), Decimal("0"))
    free = plan.debt_free_date.strftime("%B %Y") if plan.debt_free_date else "Not reached at current payments"
    summary = [["Total debt", m(total_debt)], ["Strategy", chosen.title()],
               ["Monthly debt budget", m(plan.monthly_budget)], ["Debt-free date", free],
               ["Total interest (chosen)", m(plan.total_interest)],
               ["Interest saved vs " + other.title(), m(alt.total_interest - plan.total_interest)],
               ["Savings", f"{m(saved)} of {m(target)}"]]
    story.append(_table(summary, [70 * mm, 100 * mm], header=False, align_right_from=2))
    for w in plan.warnings:
        story.append(Paragraph(escape(w), st["warn"]))

    story.append(Paragraph("Debts", st["h2"]))
    rows = [["Debt", "Type", "Balance", "APR", "Minimum", "Paid off"]]
    paid = {p["id"]: p["date"].strftime("%b %Y") for p in plan.payoff_order}
    for d in debts:
        rows.append([d.name[:34], DEBT_KINDS.get(d.kind, "Other"), m(d.balance), f"{Decimal(d.apr):.2f}%",
                     m(d.min_payment), paid.get(d.id, "-")])
    rows.append(["Extra monthly payment", "", m(user.extra_payment), "", "", ""])
    story.append(_table(rows, [48 * mm, 28 * mm, 28 * mm, 16 * mm, 24 * mm, 26 * mm], align_right_from=2))

    story.append(Paragraph("Snowball vs Avalanche", st["h2"]))
    def _row(label, fn):
        return [label, fn(plans["snowball"]), fn(plans["avalanche"])]
    cmp_rows = [["", "Snowball (smallest balance first)", "Avalanche (highest APR first)"],
                _row("Months to debt-free", lambda p: str(p.months) if p.paid_off else "600+"),
                _row("Debt-free date", lambda p: p.debt_free_date.strftime("%b %Y") if p.debt_free_date else "-"),
                _row("Total interest", lambda p: m(p.total_interest)),
                _row("Total paid", lambda p: m(p.total_paid))]
    story.append(_table(cmp_rows, [50 * mm, 60 * mm, 60 * mm]))
    if debts:
        story.append(Spacer(1, 4))
        story.append(_balance_chart(plans))

    story.append(Paragraph(f"{chosen.title()} schedule summary", st["h2"]))
    sched = [["Month", "Date", "Payment", "Interest", "Principal", "Balance left"]]
    picked = [r for r in plan.rows if r["month"] <= 12 or r["month"] % 12 == 0 or r is plan.rows[-1]]
    for r in picked[:60]:
        sched.append([str(r["month"]), r["date"].strftime("%b %Y"), m(r["payment"]), m(r["interest"]),
                      m(r["principal"]), m(r["balance"])])
    story.append(_table(sched, [16 * mm, 24 * mm, 32 * mm, 30 * mm, 32 * mm, 36 * mm], align_right_from=2))
    story.append(Paragraph("First 12 months, then one row per year and the final month.", st["small"]))

    story.append(Paragraph("Savings goals", st["h2"]))
    g_rows = [["Goal", "Target", "Saved", "Target date", "Needed / month", "Status"]]
    labels = {"reached": "Reached", "on_track": "On track", "behind": "Behind", "no_deposits": "No deposits yet",
              "overdue": "Past target date"}
    for g in goals:
        s = goal_status(g, today)
        g_rows.append([g.name[:30], m(g.target_amount), m(g.current_saved), g.target_date.strftime("%d %b %Y"),
                       m(s.required_monthly), labels[s.status]])
    if len(g_rows) == 1:
        g_rows.append(["No savings goals yet", "", "", "", "", ""])
    story.append(_table(g_rows, [44 * mm, 26 * mm, 26 * mm, 26 * mm, 26 * mm, 22 * mm], align_right_from=1))

    for ev in events:
        s = event_summary(ev)
        story.append(Paragraph(escape(f"Event budget: {ev.name} ({ev.event_date:%d %b %Y})"), st["h2"]))
        e_rows = [["Category", "Planned", "Actual", "Difference"]]
        for c in ev.categories:
            diff = Decimal(c.planned) - Decimal(c.actual)
            e_rows.append([c.name[:40], m(c.planned), m(c.actual), m(diff)])
        e_rows.append(["Total", m(s["planned"]), m(s["actual"]), m(s["planned"] - s["actual"])])
        e_rows.append(["Total budget / remaining", m(s["total"]), "", m(s["remaining"])])
        story.append(_table(e_rows, [70 * mm, 33 * mm, 33 * mm, 34 * mm]))
        for c in s["over_cats"]:
            story.append(Paragraph(escape(f"Over budget: {c.name} by {m(Decimal(c.actual) - Decimal(c.planned))}"), st["warn"]))
        pie = _budget_pie(ev)
        if pie:
            story.append(pie)

    story.append(Spacer(1, 10))
    story.append(Paragraph(f"Generated by {APP_NAME}. Developer: {DEVELOPER}. This plan is an estimate, not financial advice.",
                           st["small"]))
    doc.build(story)
    return buf.getvalue()
