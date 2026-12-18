# Changelog

## 1.1.5 - 2026-12-18
- New sales landing page inspired by the promotional mockups: lavender/white/rose hero with the heart-chart logo, bold "DebtToDream Planner" headline, "Plan Smart. Achieve More." with a gold underline, the purple tagline pill, and four colorful feature rows (Manage Your Debt, Save for Your Big Day, Track Progress, Export Your Plan).
- Live Demo Login card in the hero with one clickable Demo User block ("Click to auto-fill"). Clicking it fills Username with "demo" and Password with dots, then Sign In to Live Demo opens a private demo session. The real demo password is never placed in the page or scripts.
- New POST /demo/login (demo mode only, CSRF-protected, rate limited): accepts the auto-filled demo block, the typed DEMO_PASSWORD for "demo", or a normal account's credentials. Each demo visitor gets an isolated sandbox.
- Added a plain-English description, side-by-side Snowball vs Avalanche cards, a pastel six-card feature showcase, and a royal indigo bottom banner with trust badges and a "Try Live Demo" button.
- No Demo Admin block on the landing page. Responsive on PC, tablet and mobile.

## 1.1.4 - 2026-12-18
- One-time recovery code replaces email password reset. After sign-up or first-run admin setup, the app shows a recovery code (XXXX-XXXX-XXXX-XXXX) once, with Copy code and Download .txt buttons.
- Forgot password: enter username, recovery code and a new password. On success the password changes and a new recovery code is shown once; the used code can never be reused. Rate limited per IP and per username; demo and disabled accounts are refused with the same generic message.
- Settings: new Recovery code card (non-demo accounts) to generate a fresh code after entering the current password. Accounts created before v1.1.4 can create their first code here.
- Removed all email fields (sign-up, setup, Settings), the emailed reset link, the /reset-password route, and the SMTP / Resend / Brevo settings. Existing databases upgrade automatically (adds users.recovery_code_hash; old email columns are left unused).
- JSON backups never contain password or recovery code hashes.

## 1.1.3 - 2026-12-18
- Editable PDF plan title: Settings > Preferences now has a "PDF plan title" field (up to 80 characters, saved per user, default "My Plan"). The exported PDF shows "<App name> - <your title>" as its heading and document title.
- Existing databases upgrade automatically on startup (adds users.plan_title with default "My Plan"). The title is included in JSON backups and restored on import; older backups without it default to "My Plan".
- Snowball vs Avalanche chart lines are now easy to tell apart: Snowball is vivid orange (#ea580c), dashed, with a soft orange fill; Avalanche is emerald green (#059669), solid, with a soft green fill. The PDF projection chart uses the same colors, with Snowball dashed.

## 1.1.2 - 2026-12-18
- UI rebuilt to match the uploaded mockup. The three stylesheets (app.css, theme.css, mockup.css) are merged into one consolidated static/css/app.css, and the old override files are removed, so colors, radii, grids and breakpoints no longer fight each other.
- New inline SVG brand logo: a heart outline with rising bars and an upward arrow, used in the sidebar, mobile top bar, sign-in pages and landing page.
- Deep navy sidebar (#1c1854 to #241f6b) with white icons and labels (My Debts, Payoff Plan, Savings Goals, Event Budget, Reports & Charts), a blue-indigo active pill and the "Your Dreams are Possible!" card.
- Dashboard: 4 pastel KPI cards (Total Debt, Debt Progress with a green SVG ring, Savings Goal with a pink SVG ring, Target Date); Debt Payoff Progress with a thick emerald doughnut, centered %, Paid and Remaining, and an "Est. Debt-Free Date" pill; Your Financial Progress with a blue debt line and pink savings line (logged snapshots, or the plan projection when fewer than two snapshots exist); Next steps as a 2x2 grid of 4 colorful cards.
- My Debts: purple "+ Add Debt" button, colored icon badges per debt type, Snowball/Avalanche strategy selector cards, "View Payoff Plan" button and a soft green "You could be debt-free in X months!" banner.
- Savings Goals: goal amount, target date, monthly savings, green progress bar with "% Complete" and a purple "Update Plan" button.
- Event Budget: multi-color doughnut with the spent amount centered, color-dot legend with amounts, and a Total Budget / Remaining strip.
- Reports & Charts: summary card with a green checkmark list and prominent purple "Download PDF" buttons.
- Landing page: hero with the logo, "DebtToDream Planner", "Plan Smart. Achieve More.", a purple tagline pill, demo and sign-up buttons, and pastel preview cards.
- Mobile: white top bar with the logo and "Hello, <name>!", stacked pastel summary cards with arrows, fixed bottom nav. Tablet: compact navy icon rail.
- All backend features from v1.1.0 and v1.1.1 are unchanged. Strict CSP kept: no inline styles or scripts.

## 1.1.1 - 2026-12-18
- Dashboard "Next steps" always shows 4 helpful items: relevant alerts first, then useful actions (compare Snowball vs Avalanche, log progress, download a dated backup, export PDF).
- New design matched to the DebtToDream mockup: deep navy sidebar with white labels, blue-indigo active pill and a "Your Dreams are Possible!" card; white "Welcome back" greeting bar with avatar and sign-out; soft lavender canvas and white rounded cards.
- Dashboard: 4 pastel KPI cards (sky blue, mint green, rose pink, warm peach) with icon badges; Debt Payoff Progress ring and Financial Progress chart side by side; Next steps below.
- Purple-violet pill buttons, colorful debt type badges, Snowball/Avalanche strategy cards with gold/purple accents, green debt-free callout, colorful goal progress bars, budget summary bar.
- Chart colors: blue debt line, pink savings line, emerald payoff ring, multi-color budget doughnut.
- Responsive for PC, tablet (navy icon rail) and mobile (white top bar, stacked pastel cards, bottom nav).

## 1.1.0 - 2026-12-18
- Email address at sign-up, first-run admin setup and in Settings.
- "Forgot password?" on the sign-in page: one-time reset link, only its SHA-256 hash stored, expires after 30 minutes, older links cancelled when a new one is requested, strong password policy enforced, rate limits per IP and email, same message whether or not the email exists.
- Email delivery for reset links: SMTP, or the Resend / Brevo HTTPS APIs (useful on hosts that block outbound SMTP). Optional; configured in .env.
- Backup & restore in Settings: download your data as debttodream-backup-YYYY-MM-DD.json and import it to restore everything (max 2 MB, strict validation, atomic replace).
- Admin: "Download DB backup" for SQLite databases (debttodream-db-YYYY-MM-DD.db).
- New colorful, vibrant design with refreshed landing page, colorful stat cards, sidebar and mobile navigation; responsive layouts for PC, tablet and mobile; charts use the new palette.
- Existing v1.0.0 databases are upgraded automatically on startup (email column, reset-token table).

## 1.0.0 - 2026-12-18
First release of DebtToDream Planner.
- Accounts with Argon2id hashing, admin user list with enable/disable, first-run admin setup.
- Debts, extra monthly payment, Snowball and Avalanche plans with monthly schedule and comparisons.
- Savings goals with deposits, required monthly amount, pace and projected completion.
- Wedding/event budget with 10 preset categories, over-budget warnings and goal linking.
- Charts (local Chart.js) and monthly progress snapshots.
- PDF export with tables and charts.
- Currency and strategy settings, PWA install (manifest, service worker, icons).
- Demo mode with landing page, one-click logins and private sandboxes.
- Security hardening: CSRF, strict CSP, HSTS, secure cookies, rate limiting, input validation; optional Vibe96 embedding.
