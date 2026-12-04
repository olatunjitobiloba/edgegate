# Deployment Readiness Summary

> Template checklist populated with observed verification outputs upon completing the build and running `python verify_system.py`.

## Verification Status
- **Backend Tests (`pytest`):** [Pending — record exact passed count after project build]
- **Frontend Typecheck (`npm run typecheck`):** [Pending — record exit code after project build]
- **Frontend Build (`npm run build`):** [Pending — record exit code after project build]
- **Database Schema (`schema.sql`):** PostgreSQL DDL + Row Level Security (applied via `supabase_mcp -> apply_migration` during Phase 7)

## Provisioned Live Resources (Populated Automatically in Phase 7)
- **GitHub (Public Repo):** [Pending — `gh repo create <slug> --public ...`]
- **Supabase Project:** [Pending — `supabase_mcp` project URL + applied migrations + RLS advisor status]
- **Render Backend Service:** [Pending — `https://<slug>-api.onrender.com` + `/health` check]
- **Vercel Frontend Project:** [Pending — `https://<slug>.vercel.app` + live deployment URL]

## Secret Keys To Add Yourself (Never Stored in Git)
Once Phase 7 completes non-secret wiring, paste these private keys directly into **Render Dashboard -> Environment Variables** for `<slug>-api` (and click deploy/redeploy):
1. `SUPABASE_KEY` *(Supabase Project Settings -> API -> `service_role` secret)*
2. `SUPABASE_JWT_SECRET` *(Supabase Project Settings -> API -> JWT Secret)*
3. `OPENAI_API_KEY` *(or active AI provider API key)*

- **System Brief:** Review [`FDE_BRIEF.md`](./FDE_BRIEF.md) before demoing or discussing engineering trade-offs.
