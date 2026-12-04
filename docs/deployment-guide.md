# Deployment Playbook: GitHub + Supabase + Render + Vercel

This guide documents both the **automated Phase 7 provisioning sequence** (executed by Antigravity after Phase 6 verification passes) and the **secret keys** the builder pastes directly into provider dashboards.

---

## 0. Automated Phase 7 Sequence (Zero-Secret Infrastructure)

> Safety rule: Run `python verify_system.py`, `/code-review`, `security-review`, and `adversarial-qa-pre-push` **before** pushing or provisioning. Never commit `.env*` secrets or force-push.

1. **GitHub Public Push (`gh` CLI):**
   ```bash
   gh repo create <project-slug> --public --source=. --remote=origin --push
   ```
   *(When editing an existing repo, push cleanly to `origin/main`.)*
2. **Supabase (`supabase_mcp`):**
   - Inspect `list_organizations` / `list_projects`; create (or non-destructively target/update) the project via `create_project`.
   - Apply `schema.sql` via `apply_migration`, then run `get_advisors` (`security` and `performance`).
   - Fetch only public settings (`get_project_url`, `get_publishable_keys`).
3. **Vercel Link (`vercel-plugin_vercel` MCP):**
   - Call `list_teams` / `get_auth_user` for `teamId`, then `create_git_project` (`repo: "<owner>/<slug>"`, `rootDirectory: "web"`, `deploy: false`) so the target `.vercel.app` origin is known before Render CORS config.
4. **Render Backend (`render` CLI):**
   ```bash
   render services create --name <project-slug>-api --type web_service --runtime python --plan free \
     --repo https://github.com/<owner>/<project-slug> --branch main --root-directory backend \
     --build-command "pip install -r requirements.txt" \
     --start-command 'uvicorn app.main:app --host 0.0.0.0 --port $PORT' \
     --health-check-path /health \
     --env-var "PYTHON_VERSION=3.11.9" \
     --env-var "SUPABASE_URL=<live-supabase-url>" \
     --env-var "ALLOWED_ORIGINS=https://<live-vercel-domain>" \
     --confirm --output json
   ```
   *(If updating an existing service, use `render services update <service>` and trigger `render deploys create <service>`.)*
5. **Vercel Env & Deploy (`vercel-plugin_vercel` MCP):**
   - Set non-secret public variables (`NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_BACKEND_URL`) via `create_project_env`.
   - Trigger `create_deployment` (and confirm production alias/domain in `DEPLOYMENT_READY.md`).

---

## 1. Builder Secret-Key Handoff (Paste Directly in Provider Dashboards)

Never store secret keys in git or chat logs. Once Phase 7 finishes, paste these values directly into **Render Dashboard -> Environment** for the created `<project-slug>-api` service (then trigger a manual redeploy if needed):
- `SUPABASE_KEY` *(Supabase Project Settings -> API -> `service_role` secret)*
- `SUPABASE_JWT_SECRET` *(Supabase Project Settings -> API / JWT Settings)*
- `OPENAI_API_KEY` *(or active AI provider key)*

---

## 2. Manual Dashboard Fallback (If Any Provider Needs Re-Auth)

### Database & Auth: Supabase
1. Create a new project in the [Supabase Dashboard](https://supabase.com).
2. Open the **SQL Editor** tab and run the entire contents of `schema.sql`.
3. Copy credentials from **Project Settings -> API** (and JWT Settings):
   - `Project URL`
   - `anon public` key (frontend client only)
   - `service_role` key (server-side backend only — never expose in `web/`)
   - `JWT Secret` (for verifying Supabase Bearer tokens in FastAPI)

---

### Backend: Render (Python FastAPI)
Deploy the backend first so its production URL is ready for Vercel.

#### Option A: Via Blueprint (`render.yaml`)
1. Push your repository to GitHub or GitLab.
2. Go to [Render Dashboard](https://dashboard.render.com) -> **New -> Blueprint**.
3. Connect your repository and fill in the environment variables:
   - `SUPABASE_URL`: Your Supabase Project URL
   - `SUPABASE_KEY`: Your Supabase Service Role Key (backend server only)
   - `SUPABASE_JWT_SECRET`: Your Supabase JWT Secret (verifies user Bearer JWTs)
   - `OPENAI_API_KEY`: Your AI Provider API Key
   - `ALLOWED_ORIGINS`: Exact comma-separated origin(s), e.g. `https://your-app.vercel.app` (never `*` with credentials)

#### Option B: Manual Web Service
1. **New -> Web Service** -> Connect repository.
2. **Root Directory**: `backend`
3. **Runtime**: Python 3
4. **Build Command**: `pip install -r requirements.txt`
5. **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. **Health Check Path**: `/health`

### Frontend: Vercel (Next.js 15 App Router)
1. Go to [Vercel Dashboard](https://vercel.com) -> **Add New -> Project**.
2. Select your repository and set **Root Directory** to `web`.
3. Add Environment Variables:
   - `NEXT_PUBLIC_APP_URL`: Your Vercel production domain (e.g. `https://your-app.vercel.app`)
   - `NEXT_PUBLIC_SUPABASE_URL`: Your Supabase Project URL
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY`: Your Supabase Anon Key
   - `NEXT_PUBLIC_BACKEND_URL`: Your Render backend URL
4. Deploy, then verify `ALLOWED_ORIGINS` on Render matches the live Vercel origin exactly.

---

## 3. Production Verification Checklist
- [ ] `https://your-backend.onrender.com/health` returns `{"status":"healthy"}`.
- [ ] `https://your-app.vercel.app` renders cleanly with 0 console errors.
- [ ] Auth signup creates a row in `public.profiles` without role escalation allowed via PostgREST.
- [ ] Authenticated AI request sends `Authorization: Bearer <supabase_access_token>` and receives 200 OK without CORS errors.
