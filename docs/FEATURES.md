# DebtToDream Planner - Features (v1.1.0)

Developer: Syed Abue Tayeb Al-Zeyed

| Area | What it does |
|---|---|
| Dashboard | Total debt, debt-free date (chosen strategy), savings progress, event budget left, projection chart, up to 5 personalised next steps |
| Debts | Add/edit/delete debts (credit card, car, student, personal, mortgage, medical, BNPL, other) with balance, APR, minimum; extra monthly payment; warning when a minimum does not cover interest |
| Payoff plan | Snowball vs Avalanche side by side: debt-free date, months, total interest, interest saved, payoff order with dates; "Least interest" badge; choose your strategy; monthly schedule with per-debt payment columns (first 24 months or all) |
| Maths | Monthly interest = balance x APR / 12 (rounded to cents). Budget = all minimums + extra, constant every month, so freed-up minimums roll over. Stops at 600 months and warns when balances do not fall |
| Savings goals | Target amount/date, saved so far, required monthly amount, deposits (add/remove), 6-month pace, projected completion, status: Goal reached / On track / Behind / No deposits yet / Past target date |
| Event budget | Multiple events; 10 preset wedding categories (optional), add/edit/delete categories, planned vs actual, remaining, over-budget warnings per category and in total, planned-over-budget warning, link to a savings goal, doughnut chart |
| Charts | Balance projection (both methods), savings bars, budget doughnut, actual progress from monthly snapshots (add/delete) |
| PDF | Summary, debts, method comparison with line chart, schedule summary, goals, event budgets with pie chart |
| Settings | Display name, currency (USD, EUR, GBP, BDT, INR, AED, CAD, AUD), preferred strategy, change password |
| Admin | User list with search, counts, last sign-in, enable/disable (admins never see users' financial details) |
| Mobile | Responsive layout with bottom navigation; installable PWA (manifest, service worker, icons, offline page) |
| Demo | Landing page, one-click "Try live demo" (private sandbox, removed after 12 h) and "Demo as Admin"; reset demo data button |
| Setup | First-run page creates the admin when none exists (normal mode); no default passwords |
| Recovery code password reset (v1.1.4) | A one-time recovery code (XXXX-XXXX-XXXX-XXXX) is shown once after sign-up or setup, with Copy and Download .txt; "Forgot password?" resets the password with username + recovery code and issues a new code; Settings can generate a fresh code with the current password |
| Backup & restore (v1.1.0) | Per-user JSON backup named by date, validated import that restores everything atomically; admin SQLite database backup |
| Design (v1.1.0) | Colorful vibrant theme, gradient landing hero, colorful feature badges and stat cards, responsive PC / tablet / mobile layouts |

