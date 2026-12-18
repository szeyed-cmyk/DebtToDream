# DebtToDream Planner - Security audit (v1.1.0)

Developer: Syed Abue Tayeb Al-Zeyed · Audit date: 2026-12-18 · Scope: all code in `DebtToDream Planner Project/`

**Overall score: 93 / 100**

| Area | Result | Notes |
|---|---|---|
| Secrets | Pass | All secrets come from env/.env. `SECRET_KEY` (32+ chars) is required when `APP_ENV=production`, the app refuses to start without it. `make_env.py` generates a random key and never writes or prints passwords. `.env`, databases and venvs are excluded from the package. Render generates `SECRET_KEY`; `DEMO_PASSWORD` is `sync: false`. |
| Authentication | Pass | Argon2id (argon2-cffi defaults). Policy: 10-128 chars, 3 of 4 character classes, must not contain the username. A dummy hash is verified for unknown users to reduce user enumeration by timing. Same error for wrong user or password. Rate limiting: 5 failures per username and 20 per IP per 15 min (HTTP 429). Session regenerated on login (cleared + new CSRF token). Password change requires the current password and invalidates other sessions (session bound to a hash fingerprint). Disabled users are signed out on their next request. First-run setup only works while no admin exists; no default passwords. |
| Sessions | Pass | Signed Starlette session cookie: HttpOnly, `Secure` in production, `SameSite=Lax`; with `FRAME_ANCESTORS` set: `SameSite=None; Secure`. 12 h max age (configurable). |
| CSRF | Pass | App-wide dependency on every POST/PUT/PATCH/DELETE: synchroniser token (constant-time compare) plus Origin/Referer same-host check. Logout is POST-only. |
| Access control | Pass | Every query is filtered by `user_id` through `owned()` / `*_of()` helpers; other users' IDs return 404 (verified with a TestClient check). Event-to-goal links are validated against the owner. Admin routes require `is_admin` (404 otherwise). Demo admin cannot toggle accounts; demo users cannot change passwords; each demo visitor gets an isolated sandbox. |
| Input validation | Pass | All forms validated server-side: money parsed as `Decimal`, quantised to cents, finite, with min/max bounds; APR 0-100 %; dates bounded; text length limits and control characters stripped; choices whitelisted; per-user row limits (50 debts, 30 goals, 20 events, 40 categories, 600 deposits/snapshots) to prevent resource abuse. |
| XSS / injection | Pass | Jinja2 autoescape on; no `|safe` anywhere. Chart data is embedded with `|tojson` in `type="application/json"` blocks and parsed by an external script. SQL only via SQLAlchemy ORM / bound parameters (admin search uses a bound LIKE value with wildcards stripped). PDF text inside Paragraphs is XML-escaped; the download filename is sanitised to `[A-Za-z0-9_-]`. |
| SSRF | N/A | The app makes no outbound HTTP requests. No URL inputs. |
| File uploads | N/A | No uploads. |
| Headers / CSP | Pass | `default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'` (no inline scripts or styles; Chart.js and fonts are served locally). `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, restrictive `Permissions-Policy`, `Cross-Origin-Opener-Policy`, HSTS on HTTPS, `Cache-Control: no-store` for pages, Server header removed. With `FRAME_ANCESTORS` (validated origins only): `frame-ancestors 'self' <origins>`, no X-Frame-Options, and `https://vibe96.com` added to script-src for the demo script. API docs (/docs, /openapi.json) are disabled. |
| PWA | Pass | Service worker caches only static files; pages with personal data are never cached. |
| Dependencies | Pass | Pinned versions. `pip-audit -r requirements.txt`: **No known vulnerabilities found**. |
| Static analysis | Pass | `ruff check` (incl. flake8-bandit S rules): all checks passed. `bandit -r debttodream tools main.py`: no issues (one justified `nosec B406`: `xml.sax.saxutils.escape` is used only to escape text, never to parse XML). |

## Why not 100
- (-3) Rate limiting is in memory per process; behind several workers/instances use a shared store (e.g. Redis) or a proxy limit.
- (-2) No two-factor authentication. (A one-time recovery code for password reset was added in v1.1.4.)
- (-2) SQLite is fine for single-user/local use; use PostgreSQL (included in render.yaml and docker-compose) for multi-user production with backups.

## Recommendations for buyers
1. Always run behind HTTPS in production (Render does this).
2. Keep `DEMO_MODE=false` for real customer data and remove `FRAME_ANCESTORS` unless you embed the demo.
3. Re-run `pip-audit` before each deployment and update pinned versions when advisories appear.

## v1.1.0 additions

### Recovery codes (v1.1.4, replaces email reset)
- Codes: 16 characters from a 32-character alphabet (secrets.choice), 80 bits of entropy, shown as XXXX-XXXX-XXXX-XXXX. Only the Argon2id hash of the normalized code is stored.
- The plain code is held in the signed session only until the confirmation page is opened, then removed (shown once). Responses are no-store.
- /forgot-password: CSRF-protected; rate limited to 10 attempts per 15 minutes per IP and 5 per 15 minutes per username (HTTP 429). Wrong username, wrong code, demo accounts, disabled accounts and accounts without a code all get the same "Wrong username or recovery code." and a missing hash still costs one Argon2 verification.
- On success the password is replaced (strong password policy) and the recovery code is rotated, so a used code can never be reused. Other sessions end because sessions are bound to the password hash.
- Settings can generate a new code only with the current password (rate limited); demo accounts cannot.
- Email addresses, reset tokens and mail settings were removed; no outbound mail or network calls.

### Backup and restore
- Download contains only the signed-in user's own data; no password hashes, recovery code hashes or other users' data.
- Import: CSRF-protected, max 2 MB (checked by Content-Length and by reading at most 2 MB + 1 byte), .json extension required, strict JSON parsing (duplicate keys and NaN/Infinity rejected), format and version check, list size limits, and every field re-validated with the same Decimal bounds, length caps and date parsing as the normal forms. IDs from the file are ignored; goal links are remapped to newly created rows owned by the user, so cross-user references are impossible. All values are inserted through the ORM (no SQL injection).
- Restore runs in one transaction: invalid data or any error rolls back and the user's data stays unchanged.
- Import is blocked for demo accounts and rate limited per IP.
- Admin database backup uses SQLite's online backup API into a temporary file, is available only to non-demo admins and only on SQLite, and the temp file is deleted after sending.

### UI
- The design lives in one stylesheet (app.css; v1.1.2 merged theme.css and mockup.css into it); no inline styles or scripts, so the strict CSP is unchanged.

