# SRMS-MATE — Free production deployment (Render + Neon + Vercel)

## Architecture

- **Render Web Service** (`srms-mate-backend`, free 512 MB): Django REST API built from
  `backend/Dockerfile.render`, Gunicorn bound to `$PORT`, 2 workers x 2 threads,
  WhiteNoise serving `/static/`, migrations + `init_data` applied on startup.
- **Neon PostgreSQL** (free tier): managed via `DATABASE_URL` with `sslmode=require`.
  Local Docker Compose continues to use MySQL/MariaDB when `DATABASE_URL` is absent.
- **Vercel** (free Hobby): Vue 3 SPA built from `frontend/` with `VUE_APP_API_URL`
  pointing to the Render backend; SPA fallback routing in `frontend/vercel.json`.
- **Scheduled tasks**: free alternative via `.github/workflows/scheduled-tasks.yml`
  calling `POST /api/tasks/run-scheduled/` with `X-Cron-Secret`.

## Render configuration

| Setting | Value |
|---|---|
| Blueprint | `render.yaml` (branch `main`) — or manual Web Service |
| Runtime | Docker |
| Dockerfile Path | `backend/Dockerfile.render` |
| Docker Context | `./backend` |
| Plan | Free |
| Health Check Path | `/health/` |

Required Render environment variables (set in Dashboard, never commit):

| Variable | Example / notes |
|---|---|
| `DATABASE_URL` | Neon connection string (`postgresql://...?sslmode=require`) |
| `SECRET_KEY` | Long random Django secret (generate with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`) |
| `DEBUG` | `False` |
| `DJANGO_SETTINGS_MODULE` | `gimao.settings` |
| `ALLOWED_HOSTS` | `srms-mate-backend.onrender.com` |
| `CORS_ALLOWED_ORIGINS` | `https://<your-project>.vercel.app` |
| `FRONTEND_URL` | `https://<your-project>.vercel.app` |
| `CSRF_TRUSTED_ORIGINS` | `https://<your-project>.vercel.app` |
| `GEMINI_API_KEY` | Google Gemini key for `/api/chatbot/` |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` |
| `CRON_SECRET` | Random secret shared with GitHub Actions (no default) |
| `DJANGO_SUPERUSER_USERNAME` / `_PASSWORD` / `_EMAIL` | Optional; auto-creates Django Admin superuser |

## Vercel configuration

| Setting | Value |
|---|---|
| Root Directory | `frontend` |
| Framework Preset | Vue.js (Vue CLI / Webpack) |
| Build Command | `npm run build` |
| Install Command | `npm ci --no-audit --no-fund` |
| Output Directory | `dist` |

Required Vercel environment variable:

| Variable | Value |
|---|---|
| `VUE_APP_API_URL` | `https://<your-render-service>.onrender.com/api/` |

`frontend/vercel.json` rewrites all non-asset routes to `/index.html` for Vue Router
history mode. Local development keeps `/api/` proxied to `http://localhost:8000`.

## Database initialization and administrator

1. `python manage.py migrate --noinput` runs automatically at Render startup.
2. `python manage.py init_data` runs automatically (idempotent: roles, modules, permissions).
3. First application login: username `responsable` (created by initial data with no
   password) → set a password at `/set-password`.
4. Django Admin superuser: set `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD`,
   `DJANGO_SUPERUSER_EMAIL` in Render and redeploy; or run
   `python manage.py createsuperuser` via Render Shell.

## Free-tier limitations

- **Ephemeral media:** Render's free web service has no persistent disk; uploaded
  images/documents under `/app/media` are lost on redeploy/restart. Free alternatives:
  Cloudinary (free tier) for images/documents, or an S3-compatible free bucket with a
  custom Django storage backend. Persistent media on Render requires a paid disk.
- **Scheduled tasks:** free web services sleep after inactivity and cannot run
  `django-crontab` inside the dyno. Use the free GitHub Actions cron workflow above;
  note Render's 15-minute spin-down adds latency on the first scheduled call.
- **Cold starts:** first request after idle can take ~30-60 seconds; Gemini calls may
  time out on the first cold request.
- **Neon free tier:** compute autosuspends when idle; requires SSL (`sslmode=require`,
  enforced automatically by `DATABASE_URL` handling).

## Verification checklist

- `GET https://<render-service>.onrender.com/health/` → `{"status":"ok", ...}`
- Login, `/set-password`, equipment, work orders, DI/BT, inventory, dashboards
- AI Assistant responds when `GEMINI_API_KEY` is set (503 configuration error otherwise)
- Vercel SPA deep links (e.g. `/EquipmentList`) load without 404
- `POST /api/tasks/run-scheduled/` returns `403` without `X-Cron-Secret`
