# RAMU deployment (capstone prototype)

> RAMU is a **capstone prototype**, not a production-certified agricultural advisory service. Answers are
> informational, can be wrong, and farmers should confirm with their KVK / agriculture officer before acting.

## Architecture (all free tier)

| Part | Provider | Why / limits |
|---|---|---|
| Frontend (static) | Render Static Site | Free, global CDN. Bandwidth shared with the monthly allowance. |
| Backend (FastAPI) | Render Web Service, Free | Sleeps after 15 min idle (~1 min cold start); 512 MB RAM (RAMU uses ~150 MB); **ephemeral disk**; 750 instance-hours/month. |
| Database | **Neon Postgres, Free** | Persistent. 1 GB storage (RAMU uses ~25 MB), scales to zero after 5 min idle (first query is slower), 6-hour point-in-time restore, 100 CU-hours/month. |
| AI model | Your OpenAI-compatible endpoint | **Must be reachable from the internet** (see below). |
| Image storage | none needed | Uploaded crop photos are analysed in memory and never written to disk or the DB. |

Not used on purpose: Render's free Postgres (expires after 30 days, no backups) and SQLite on Render's free disk (wiped on every restart/redeploy).
The RAG index (`agricultural_data/index`, `processed/chunks.json`) is committed in git, so no extra storage is needed; the raw PDFs are not required at runtime.

## One-time setup

1. **Commit and push** the project (including `frontend/src/components/`, `backend/scripts/`, `render.yaml`) to GitHub. `.env` and `*.sqlite3` are git-ignored and must stay out of git.
2. **Neon**: create a project, copy the connection string (`postgresql://...?sslmode=require`).
3. **Migrate existing data** (backs up the SQLite file first, aborts if the target already has rows):
   ```powershell
   $env:TARGET_DATABASE_URL = "<neon connection string>"
   $env:PYTHONPATH = "backend"
   python backend/scripts/migrate_sqlite_to_db.py --source backend/db.sqlite3
   ```
   If you skip this the backend still works: it creates empty tables on first start (mandi/rainfall data can be re-synced with `backend/app/services/sync_gov_data.py`; existing chat sessions would be lost).
4. **AI endpoint** (Render cannot reach `localhost:20128`). Use the local gateway + a Cloudflare Quick Tunnel:
   - Keep `AI_GATEWAY_TOKEN` (in the git-ignored `.env`) secret; start the gateway: `python backend/scripts/ai_gateway.py` (listens on 127.0.0.1:8787 only; forwards just `POST /v1/chat/completions` and `GET /v1/models`; no streaming).
   - Tunnel only the gateway port: `cloudflared tunnel --url http://127.0.0.1:8787` (never port 20128). The `https://*.trycloudflare.com` URL changes every run, so update `AI_API_BASE_URL` (`<url>/v1`) on Render each time. Your PC, OmniRoute, the gateway and the tunnel must all be running.
   - On Render set `AI_API_KEY` = the `AI_GATEWAY_TOKEN` value (not the OmniRoute key) and `AI_MODEL_NAME` = the gateway's allowed model.
   - Alternatively use any hosted OpenAI-compatible endpoint with its own key.
5. **Render**: New → Blueprint → select the repo (reads `render.yaml`). Fill the `sync: false` variables in the dashboard:
   `DATABASE_URL`, `AI_API_BASE_URL`, `AI_API_KEY`, `DATA_GOV_API_KEY`, `CORS_ALLOWED_ORIGINS` (frontend URL, no trailing slash), and on `ramu-web`: `VITE_API_BASE_URL` (backend URL).
   Service URLs are only known after creation; set the two URL variables, then redeploy both services.
6. Verify: `https://<api>/health` → `{"status":"ok"}`, open the frontend, send a Hindi message, reload the page (history should return).

## Environment variables

Backend (Render dashboard; never in frontend): `APP_ENV=production`, `DATABASE_URL`, `CORS_ALLOWED_ORIGINS`, `AI_PROVIDER`, `AI_API_BASE_URL`, `AI_API_KEY`, `AI_MODEL_NAME`, `DATA_GOV_API_KEY`, `DATA_GOV_*_RESOURCE_ID`, `RATE_LIMIT_CHAT_PER_MINUTE`, `RATE_LIMIT_SESSIONS_PER_MINUTE`.
Frontend (build time, public): `VITE_API_BASE_URL` only. API keys must never be given a `VITE_` prefix.

## Backups

- Neon free: 6-hour instant restore only. Take a manual dump regularly:
  `pg_dump "<neon connection string>" -Fc -f ramu_backup.dump` (restore with `pg_restore`).
- The local SQLite file and `.bak_*` copies stay on your machine (git-ignored).

## Known limitations

- Free backend sleeps when idle: first request after idle takes ~1 minute (plus a Neon wake-up).
- Rate limiting is in-memory per instance and per client IP; it resets on restart.
- Sessions are anonymous bearer tokens stored in browser localStorage.
- Knowledge/crop-health coverage: wheat and paddy pilot only. Mandi data is the portal's previous-day data; rainfall and crop-production datasets are historical.
- Voice and camera depend on the browser (HTTPS is required for microphone/camera; Render provides it).
