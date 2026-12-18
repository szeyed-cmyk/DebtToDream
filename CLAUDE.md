# CLAUDE.md - notes for AI coding assistants

Project: **DebtToDream Planner** (FastAPI). Developer: Syed Abue Tayeb Al-Zeyed.

- Code lives in `DebtToDream Planner Project/`; package `debttodream`. Entry: `main.py` (`uvicorn main:app`).
- `config.py` reads env only; `SECRET_KEY` is mandatory when `APP_ENV=production`.
- `calc.py` is pure planning maths (snowball/avalanche, goal pacing). Keep it free of DB code.
- `services/planning.py`: always fetch rows with `owned()` or `*_of()` helpers so queries stay scoped to `user_id`. Return 404 for other users' IDs.
- `security/`: CSRF dependency is app-wide (every POST needs `csrf_token`), security headers middleware builds the CSP. Never add inline `<script>` or `style=""`; put chart data in `<script type="application/json">` with `|tojson`.
- Money: `Decimal` everywhere, parsed by `services/validate.money()` with bounds.
- Templates: Jinja2 autoescape; never use `|safe` on user data.
- Demo: `services/demo.py` (sandbox per visitor, deleted after 12 h; demo accounts cannot change passwords; demo admin cannot toggle users).
- Checks: `ruff check .`, `bandit -r debttodream`, `pip-audit -r requirements.txt`; smoke test in `tests/`.
- Do not add email addresses, phone numbers or social links anywhere.
