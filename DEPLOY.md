# Launch Bursa Insight as a website — step by step

The backend now serves the frontend too, so the **whole app is one service**.
You run/deploy *one* thing and get the full website + API.

---

## PART A — Run it locally as one website (simplest)

### A1. Install dependencies into a project venv (one-time)
> Use a dedicated **virtual environment**, not the Anaconda base env. The base
> env has numpy 2 / pandas 3, which are incompatible with the pinned versions and
> spam `_ARRAY_API not found` errors. The venv below installs the exact pinned set.
```powershell
cd "C:\Users\lukey\Bursa market Screener\bursa-insight\backend"
& "$env:USERPROFILE\anaconda3\python.exe" -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
```

### A2. Start the one server (frontend + API + data sources)
```powershell
& ".\.venv\Scripts\python.exe" -m uvicorn app.main:app --port 8000
```
> If you see `Errno 10048 ... address in use`, a server is already on port 8000.
> Free it: `Get-NetTCPConnection -LocalPort 8000 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }` — or just use `--port 8001`.

### A3. Open the website
Go to **http://127.0.0.1:8000** — that's the full app (no separate frontend
server needed). The API docs are at http://127.0.0.1:8000/docs.

> You no longer need the `http.server 5500` step — that was only for editing the
> frontend separately. Opening `:8000` serves everything.

### A4. (Optional) Let others on your Wi-Fi see it
Start it bound to all interfaces, then share your PC's LAN IP:
```powershell
& "$env:USERPROFILE\anaconda3\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000
# others on the same network open  http://<your-LAN-IP>:8000
ipconfig    # find your IPv4 address
```

---

## PART B — Deploy it to the public internet (free)

We'll use **Render.com** (free Python hosting, easiest). You get a public URL
like `https://bursa-insight.onrender.com`.

> ⚠️ **Read this first — the scraping caveat.** klsescreener and Yahoo Finance
> sometimes **block datacenter/cloud IPs**. Locally your home IP works great; on a
> cloud host quotes/charts *may* be rate-limited or empty. The app degrades
> gracefully (cached + fallback lists), but for a rock-solid public site you may
> later need a paid data feed or a proxy. For a demo/portfolio site, Render is fine.

### B1. Put the project on GitHub
1. Create a free GitHub account if you don't have one.
2. Make a new **empty** repository, e.g. `bursa-insight`.
3. From the project folder, push it (run in PowerShell):
```powershell
cd "C:\Users\lukey\Bursa market Screener\bursa-insight"
git init
git add .
git commit -m "Bursa Insight"
git branch -M main
git remote add origin https://github.com/<your-username>/bursa-insight.git
git push -u origin main
```
(The included `.gitignore` keeps caches/secrets out of the repo.)

### B2. Create the Render service (+ database)
1. Sign up at **https://render.com** (free, sign in with GitHub).
2. Click **New +** → **Blueprint**.
3. Pick your `bursa-insight` repo. Render reads the included **`render.yaml`** and
   pre-fills everything — **a web service AND a free Postgres database** (`bursa-db`):
   - Root dir: `backend`
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Database: `bursa-db` — its connection string is wired into the app as
     `DATABASE_URL` automatically, so **email/password accounts persist** across
     redeploys (no manual database setup).
4. Click **Apply** / **Create**. First build takes ~3–5 min (the database is
   created first, then the web service).

> **Free Postgres caveats:** Render's free database has a modest size limit and,
> on legacy free plans, may expire after ~30–90 days (you'll get an email). For a
> long-lived site, upgrade the database to a paid tier later — no code change
> needed. If you ever remove the database, the app automatically falls back to a
> local SQLite file (accounts then don't survive redeploys again).

### B3. Open your live website
Render gives you a URL like **`https://bursa-insight.onrender.com`**. Open it —
that's your public Bursa Insight. The frontend talks to the same origin
automatically (no config needed).

### B4. Updating the live site
Just push to GitHub; Render auto-redeploys:
```powershell
git add .
git commit -m "update"
git push
```

---

## Sign-in

Sign-in is currently **switched off**: every page and API route is open, and
`GET /api/config` reports `{"auth_required": false}`. Google sign-in (the Google
Cloud OAuth client) has been removed completely.

The email+password account code is still in the backend for later. If you turn
it back on, set a private signing secret first:

- **`BURSA_JWT_SECRET`** signs login tokens. If unset, the app uses a PUBLIC dev
  default and anyone could forge a login. On Render, `render.yaml` sets
  `generateValue: true`, so Render creates a strong secret automatically.

## Email confirmation for email+password sign-up (Gmail)

When someone signs up with an email + password, the app emails them a link to
confirm the address; they can't sign in until they click it. To send those emails
through Gmail:

> Until you do this, sign-up still works in **dev mode** — the confirmation link is
> printed to the **server logs** (Render → your service → Logs) instead of emailed.
> Good for testing; do the steps below before real users sign up.

- [ ] **1. Turn on 2-Step Verification** on the Gmail account you'll send from:
      **https://myaccount.google.com/security** → *2-Step Verification* → follow the
      prompts. (Google only allows "app passwords" once this is on.)
- [ ] **2. Create an App Password:** go to **https://myaccount.google.com/apppasswords**,
      type a name like `Bursa Insight`, click **Create**, and copy the **16-character
      password** it shows (spaces don't matter). This is NOT your normal Gmail password.
- [ ] **3. Add these Environment Variables** in the Render dashboard (your service →
      **Environment**), then **Save** (Render redeploys):
      - `BURSA_SMTP_USER` = your full Gmail address (e.g. `you@gmail.com`)
      - `BURSA_SMTP_PASSWORD` = the 16-character app password from step 2
      - `BURSA_SMTP_FROM` = your Gmail address (same as USER)
      - `BURSA_PUBLIC_URL` = your live URL, e.g. `https://bursa-insight.onrender.com`
        (so the confirmation link points at the real site)
- [ ] **4. Test:** sign up on the live site with an email you can open, then click the
      link in the email — it should confirm the account and sign you in.

> **Locally**, put the same values in `backend/.env` (see `.env.example`) if you want
> to test real emails from your PC — otherwise the link just prints to your console.
> Gmail free sending is ~500 emails/day and mail can land in spam; for higher volume
> or better deliverability, switch to a transactional provider (SendGrid/Resend) —
> same `BURSA_SMTP_*` variables, different host/user/password.

## Notes & troubleshooting

- **Free tier sleeps** after ~15 min idle; the first visit then takes ~30s to wake.
- **First sector-rotation load** is slow (~1–2 min, 13 sector scrapes) then cached.
- **Empty data on the cloud host** = the scraping caveat above. Try `/api/refresh`,
  or consider a paid data feed for production.
- **Custom domain / always-on** = Render's paid plan, or hosts like Railway/Fly.io
  (same `Procfile` works).
- **Secrets** (if you add a keyed provider later) → set them as **Environment
  Variables** in the Render dashboard, never in the repo.
