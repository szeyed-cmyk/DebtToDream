# DebtToDream Planner - debt payoff and wedding/event savings planner
# Developer: Syed Abue Tayeb Al-Zeyed
"""Currency list and money formatting."""
from __future__ import annotations

from decimal import Decimal

CURRENCIES = {
    "USD": ("$", "US Dollar"),
    "EUR": ("\u20ac", "Euro"),
    "GBP": ("\u00a3", "British Pound"),
    "BDT": ("\u09f3", "Bangladeshi Taka"),
    "INR": ("\u20b9", "Indian Rupee"),
    "AED": ("AED ", "UAE Dirham"),
    "CAD": ("C$", "Canadian Dollar"),
    "AUD": ("A$", "Australian Dollar"),
}
PDF_SAFE = {"USD", "EUR", "GBP", "CAD", "AUD"}


def symbol(code: str) -> str:
    return CURRENCIES.get(code, CURRENCIES["USD"])[0]


def fmt(amount, code: str = "USD", pdf: bool = False, decimals: int = 2) -> str:
    value = Decimal(amount or 0)
    sign = "-" if value < 0 else ""
    body = f"{abs(value):,.{decimals}f}"
    if pdf and code not in PDF_SAFE:
        return f"{sign}{code} {body}"
    return f"{sign}{symbol(code)}{body}"
