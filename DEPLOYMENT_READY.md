# EdgeGate — Deployment Ready & Builder Handoff

## 1. Live Provisioned Infrastructure
- **GitHub Public Repository**: `https://github.com/olatunjitobiloba/edgegate` (branch `main`)
- **Supabase Project**: `edgegate` (`tbahysuhgdndvubyzrgd`, region `eu-west-1`, status `ACTIVE_HEALTHY`)
  - **Project URL**: `https://tbahysuhgdndvubyzrgd.supabase.co`
  - **Publishable / Anon Key**: `sb_publishable_yOcQkjdS8m0MMjed5A1Mhg_rhUHF5Ty`
  - **Schema**: `schema.sql` applied via migration `init_edgegate_schema` (RLS enabled on all tables)

## 2. Verification Gate Status
- `python verify_system.py` — **ALL PASSED**:
  - `pytest`: 6/6 passed (`health/metrics`, `runanywhere-rcli` preset, JWT fail-closed auth, 7-verdict deterministic grader, SSRF + Fernet encryption, end-to-end eval/simulate/policy export)
  - `npm run typecheck`: passed (`tsc --noEmit`)
  - `npm run build`: passed (`next build`)

## 3. Render Backend Deployment (`backend/`)
Deploy `backend/` as a Python Web Service on Render (via `render.yaml` or Render Dashboard):
- **Root Directory**: `backend`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/health`
- **Non-Secret Env Vars**:
  - `PYTHON_VERSION=3.11.9`
  - `APP_NAME=EdgeGate AI Systems & Eval Engine`
  - `SUPABASE_URL=https://tbahysuhgdndvubyzrgd.supabase.co`
  - `ALLOWED_ORIGINS=<your-vercel-production-url>`
- **Secret Env Vars (add directly in Render Dashboard)**:
  - `SUPABASE_KEY` (Supabase `service_role` key from `https://supabase.com/dashboard/project/tbahysuhgdndvubyzrgd/settings/api`)
  - `SUPABASE_JWT_SECRET` (Supabase JWT Secret from `https://supabase.com/dashboard/project/tbahysuhgdndvubyzrgd/settings/jwt`)
  - `FERNET_SECRET_KEY` (generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`)

## 4. Vercel Frontend Deployment (`web/`)
Import `https://github.com/olatunjitobiloba/edgegate` in Vercel (`https://vercel.com/new`):
- **Root Directory**: `web`
- **Framework Preset**: Next.js
- **Public Env Vars**:
  - `NEXT_PUBLIC_SUPABASE_URL=https://tbahysuhgdndvubyzrgd.supabase.co`
  - `NEXT_PUBLIC_SUPABASE_ANON_KEY=sb_publishable_yOcQkjdS8m0MMjed5A1Mhg_rhUHF5Ty`
  - `NEXT_PUBLIC_BACKEND_URL=<your-render-backend-url>`
