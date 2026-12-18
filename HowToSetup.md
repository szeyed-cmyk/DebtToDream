# How to set up DebtToDream Planner

Developer: Syed Abue Tayeb Al-Zeyed

## 1. Windows (your PC)
1. Install **Python 3.12** from python.org. The installer adds the `py` launcher, which the start script uses.
2. Unzip the package and open the `DebtToDream Planner Project` folder.
3. Double-click **start.bat**.
   - First run creates a virtual environment, installs the requirements and writes a `.env` file with a random `SECRET_KEY`.
   - The browser opens http://127.0.0.1:8000.
4. **First launch:** the setup page asks you to create the admin account (name, username, password). No default password exists.
5. Demo mode instead: run `start.bat --demo` from a Command Prompt in that folder. The landing page shows the "Try live demo" and "Demo as Admin" buttons.

Manual commands (Command Prompt, inside the project folder):
```
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe tools\make_env.py
.venv\Scripts\python.exe tools\run_server.py --open
```
To switch between demo and normal mode later, edit `DEMO_MODE` in `.env` and restart.

## 2. Render (live demo or production)
1. Push the ZIP contents to a GitHub repository (keep `render.yaml` at the top level).
2. In Render: **New → Blueprint**, pick the repository.
3. Render creates the web service `debttodream` and a free PostgreSQL database `debttodream-db`. `SECRET_KEY` is generated for you.
4. Render asks for `DEMO_PASSWORD` (sync: false). Enter any strong password; it is only used for typed sign-in to the demo accounts and is never shown.
5. Open the service URL. With `DEMO_MODE=true` the landing page appears first.
6. **For real customers:** set `DEMO_MODE=false`, remove `FRAME_ANCESTORS` if you do not embed the demo, redeploy and create the admin on the setup page.

## 3. Docker
```
cp .env.example .env      # then set SECRET_KEY and POSTGRES_PASSWORD
docker compose up -d --build
```
Open http://localhost:8000. Data is stored in the `pgdata` volume.

## Environment variables
| Variable | Purpose |
|---|---|
| `APP_ENV` | `production` (default; requires SECRET_KEY, secure cookies) or `development` |
| `SECRET_KEY` | 32+ random characters, signs the session cookie |
| `DATABASE_URL` | PostgreSQL URL; empty = SQLite file in `data/` |
| `DEMO_MODE` | `true` shows the landing page and demo logins |
| `DEMO_PASSWORD` | Optional password for typed sign-in as `demo` / `demoadmin` (never displayed) |
| `FRAME_ANCESTORS` | e.g. `https://vibe96.com https://*.vibe96.com` to allow embedding the demo |
| `ALLOW_SIGNUP` | `true` (default) lets visitors create accounts |
| `SESSION_COOKIE_SECURE` | Defaults to `true` in production. Set `false` only for plain-HTTP local Docker testing |
| `SESSION_MAX_AGE` | Session length in seconds (default 43200 = 12 h) |

## Install on a phone
- **Android (Chrome):** open the site → menu ⋮ → **Install app**.
- **iPhone (Safari):** open the site → Share → **Add to Home Screen**.
HTTPS is needed for install (Render provides it).

## Forgot password and recovery codes
When you create an account (or the first admin account), the app shows a **recovery code** such as XXXX-XXXX-XXXX-XXXX once. Save it somewhere safe: copy it or download it as a .txt file.

If you forget your password, click **Forgot password?** on the sign-in page and enter your username, your recovery code, and a new password. The app then shows a **new** recovery code once; the old one stops working.

To get a new code at any time, open **Settings**, find **Recovery code**, enter your current password and click **Generate new recovery code**. No email or mail server is needed.

Accounts created before v1.1.4 have no recovery code yet. Sign in and generate one in Settings. Existing databases are upgraded automatically on startup.

## Backup and restore
- **Settings, Backup & restore, Download backup** saves debttodream-backup-YYYY-MM-DD.json with your preferences, debts, savings goals and deposits, event budgets and snapshots.
- **Import backup** replaces your current data with the file (after a confirmation). Invalid files are rejected and nothing changes. Import is off for demo accounts.
- **Admin, Download DB backup** (SQLite only) saves the whole database as debttodream-db-YYYY-MM-DD.db. On PostgreSQL use your host's backup tools (e.g. pg_dump).
