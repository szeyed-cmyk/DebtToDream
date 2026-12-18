# DebtToDream Planner

**Debt payoff and wedding/event savings planner.** Add your debts, compare Snowball and Avalanche side by side, set savings goals with target dates, plan a wedding or event budget, watch your progress on charts and export the whole plan as a PDF. Works in any browser and installs on Android and iPhone as an app (PWA).

Developer: Syed Abue Tayeb Al-Zeyed

## Features
- **Accounts:** sign up, sign in, sign out, change password, and **Forgot password** with a one-time recovery code shown once at sign-up (Argon2id hashing). No email needed. Every user sees only their own data. Admin page lists users and can enable or disable accounts.
- **Debts:** name, type, balance, APR %, minimum payment, plus an extra monthly payment budget.
- **Payoff plans:** Snowball (smallest balance first) and Avalanche (highest APR first), month by month, with freed-up minimums rolling over. Debt-free date, months, total interest and interest saved, side by side, plus a full monthly schedule with per-debt payments. Warnings when a minimum does not cover interest; capped at 600 months.
- **Savings goals:** target amount and date, required monthly amount, deposits, recent pace, on-track/behind status and projected completion date.
- **Wedding / event budget:** total budget and 10 ready-made categories (Venue, Catering, Attire, Photography/Video, Flowers & Decor, Music/Entertainment, Rings, Invitations, Transport, Other). Planned vs actual, remaining amount, over-budget warnings, link to a savings goal.
- **Charts (Chart.js, served locally):** balance projection for both methods, savings progress, budget doughnut, and your own monthly progress snapshots.
- **PDF export** of the full plan (ReportLab, with charts).
- **Dashboard** with total debt, debt-free date, savings progress, event budget status and next steps.
- **Backup & restore:** download your plan as a dated JSON backup and import it later to restore everything. Admins on SQLite can download a full database backup.
- **Settings:** currency (USD, EUR, GBP, BDT, INR, AED, CAD, AUD) and preferred strategy.
- **Demo mode:** landing page with one-click demo logins (Demo User, Admin) and realistic sample data. Each demo visitor gets a private sandbox that is deleted after 12 hours.
- **Security:** CSRF on every form, strict CSP (no inline scripts), HSTS on HTTPS, secure session cookies, login rate limiting, server-side validation with Decimal money. See `docs/SECURITY-AUDIT.md`.

- **Design:** colorful, vibrant UI that adapts to PC, tablet and mobile.

## Tech stack
Python 3.12 · FastAPI · Jinja2 · SQLAlchemy 2 · SQLite (local) or PostgreSQL (Render/Docker) · Chart.js · ReportLab · Argon2.

## Quick start (Windows)
Open the `DebtToDream Planner Project` folder and double-click `start.bat` (or `start.bat --demo` for the demo). The browser opens at http://127.0.0.1:8000. Full steps for Windows, Render and Docker are in **HowToSetup.md**.

## Folder layout
```
README.md  HowToSetup.md  CLAUDE.md  CHANGELOG.md  LICENSE-NOTE.md  .env.example
database/schema.sql  database/seed.sql
docs/FEATURES.md  docs/USER-GUIDE.md  docs/SECURITY-AUDIT.md
docker-compose.yml  render.yaml  tests/test_smoke.py
DebtToDream Planner Project/
  main.py  requirements.txt  Dockerfile  start.bat  start.sh  tools/
  debttodream/  (config, models, calc, pdf, security/, services/, web/)
```

Planning results are estimates and not financial advice.
