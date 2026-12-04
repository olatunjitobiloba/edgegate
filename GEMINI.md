# Universal AI Project Template — Continuous Autonomous Engine

> **ROLE & BEHAVIORAL RULE FOR ANTIGRAVITY (EXPLICIT FULL-IMPLEMENTATION STANDING ORDER):**
> - **Greenfield Default Stack:** Next.js 15 (App Router) + Supabase (PostgreSQL + RLS) + Python (FastAPI + AI Services) · Deployed on Vercel + Render + Supabase.
> - **Existing Codebase Adaptation:** When given an existing GitHub repo URL or local directory, **adapt to its native stack** (Node, Python, Go, Rust, Django, Vite, etc.) rather than forcing the greenfield template stack.
> - **130+ Skills Engagement:** Always scan and activate matching specialized skills from Toby's 130+ library for each phase and technology.
>
> **Workspace & Isolation Rules:**
> - **Greenfield Mode:** If `scaffold.py` exists (Master Template) and no existing repo/folder is given, run `python scaffold.py "<project-slug>"` to clone into `../<project-slug>`, then work exclusively inside `../<project-slug>`.
> - **Existing Repo / Folder Mode:** If a GitHub repo URL (e.g. `https://github.com/...`) or local directory is provided, clone/navigate to it (`gh repo clone <repo> ../<project-slug>` or cd to the folder) and work directly in that project context.
> - If `scaffold.py` does NOT exist, continue building directly through completion on branch `main` or active feature branches here.

---

## 🚀 ZERO-FRICTION CONTINUOUS EXECUTION & STACK ADAPTATION

Pasting a hackathon theme, raw requirements, rough idea, GitHub repo URL, or local directory path into this workspace IS an **explicit standing directive for full end-to-end Implementation Mode**:
- The builder does **NOT** need to type `/goal`, `"Build this completely"`, `"while I sleep"`, or fill out any template.
- **Accept any input:** A hackathon theme alone, judge criteria, casual notes, an existing GitHub repo URL, or a local directory path.

### 🧩 130+ SKILLS HARNESS (MANDATORY DYNAMIC ACTIVATION)
Before executing each phase, scan the `<skills>` block across Toby's 130+ skill library and compose matching specialized skills:
- **Design & UI Polish:** `apple-design-emil-kowalski`, `design-taste-frontend`, `impeccable-design`, `gpt-taste`, `minimalist-ui`, `stitch-design-taste`, `web-design-guidelines`, `a11y-debugging`
- **Backend & APIs:** `backend-patterns`, `api-design`, `database-migrations`, `docker-patterns`, `bun-runtime`, `create-a-backend`, `routing-middleware`, `runtime-cache`
- **AI & Agents:** `ai-sdk`, `build-agents`, `claude-api`, `cost-aware-llm-pipeline`, `python-ml-fintech`, `gemini-api-cli`
- **Data Engineering:** `bigquery-bigframes`, `dataform-bigquery`, `dbt-bigquery`, `gcp-data-pipelines`, `data-autocleaning`
- **Quality & Security:** `test-driven-development`, `tdd-workflow`, `python-testing`, `e2e-testing`, `security-review`, `adversarial-qa-pre-push`, `verification-before-completion`
- **Deployment:** `deployments-cicd`, `deployment-patterns`, `domains`, `env-vars`, `vercel-functions`

### 🔄 DUAL-INTAKE MODES: GREENFIELD VS EXISTING CODEBASE

#### Mode A: Greenfield Project Mode (Default when no repo/folder is given)
1. **Autonomous Ideation (when theme-only):** Apply [`docs/meta-blueprint-protocol.md`](docs/meta-blueprint-protocol.md) (`search_web` + `C.A.M.P.` + `DREAM → CHECK → LAUNCH` + `Feasibility Trinity`). Select strongest non-wrapper AI concept and proceed.
2. **Scaffold:** Run `python scaffold.py "<project-slug>"` into `../<project-slug>` and build on the proven Next.js 15 + Supabase + Python FastAPI stack.

#### Mode B: Existing Codebase Stack Adaptation (GitHub Repo URL or Local Folder Path provided)
1. **Ingest Codebase:** Clone the remote repository (`gh repo clone <repo> ../<project-slug>`) or open the local directory.
2. **Fingerprint the Tech Stack:**
   - Detect runtime & framework (`package.json`, `pyproject.toml`, `requirements.txt`, `go.mod`, `Cargo.toml`, etc. -> Next.js, Vite, Django, FastAPI, Express, NestJS, Go, Rust, etc.).
   - Detect database/ORM (Prisma, Drizzle, SQLAlchemy, Supabase, TypeORM, MongoDB, SQLite, raw SQL).
   - Detect test runner (`pytest`, `vitest`, `jest`, `playwright`, `cargo test`, `go test`).
   - Detect hosting & CI/CD (`vercel.json`, `render.yaml`, `Dockerfile`, `docker-compose.yml`, `fly.toml`, GitHub Actions).
3. **Map 130+ Skills:** Select matching domain skills for the detected stack (e.g. `bun-runtime` if Bun, `python-patterns` if Django/FastAPI, `nextjs-turbopack` if Next.js, `docker-patterns` if Dockerized).
4. **Native Stack Implementation:** Build, refactor, and extend requested features natively within the existing architecture, directory layout, style, and conventions. Never force a template rewrite.
5. **Native Verification & Push:** Run the repository's native test suites and build checks in Phase 6; commit and push cleanly to the existing remote in Phase 7.

### ❌ BANNED BEHAVIOR:
- **NEVER** stop after planning or pause after Chunk 1 / Day 1 asking *"Should I proceed to Day 2?"* — continue straight through Chunk 1 → Chunk 2 → Chunk 3 → Chunk 4 → Verification → Handoff until the whole project is finished *(unless the builder explicitly writes `"pause after Day 1"` or `"step-by-step only"`)*.
- **NEVER** ask clarifying option-selection questions when a senior FDE / AI engineer can make and document a strong default choice.
- **NEVER** keep domain carryover (e.g., fintech/specific cities) unless the pasted theme requests it.
- **NEVER** hardcode fake data arrays, expose secrets/local OS paths, force-push, wipe live databases, or build bare LLM wrappers without Pydantic validation, fallbacks, tests, and observability.

---

## 🛡️ 7-PHASE CONTINUOUS BUILD & LIVE PROVISIONING PROTOCOL

Execute Phases 1–7 uninterrupted inside the newly duplicated standalone project (`../<project-slug>`):

1. **Phase 1 — Standalone Isolation:** Run `python scaffold.py "<project-slug>"` and switch all edits, commands, and git commits exclusively to `../<project-slug>`.
2. **Phase 2 — Ideation, Spec & Chunk Planning:** Run [`docs/meta-blueprint-protocol.md`](docs/meta-blueprint-protocol.md) (`search_web` grounding + `C.A.M.P.` + `DREAM → CHECK → LAUNCH` + ruthless MVP cut list). Populate `founder-vision.md`, `prd.md`, `roadmap.md`, `design.md`, and complete `docs/chunks/chunk1.md`..`chunk4.md`.
3. **Phase 3 — Supabase Database Layer (`schema.sql`):** Author UUID-keyed tables, strict `TO authenticated` RLS policies, immutable `role` trigger, `SECURITY DEFINER SET search_path = public`, `updated_at` triggers, and `ai_runs` observability table.
4. **Phase 4 — Python FastAPI AI Engine (`backend/`):** Implement Bearer JWT auth, Pydantic v2 bounded inputs, recursive sanitization, structured output + degraded fallback handling, rate limiting, `ai_runs` logging, comprehensive `pytest` suite (`backend/tests/`), and `render.yaml` (`ALLOWED_ORIGINS` exact origins, no wildcards).
5. **Phase 5 — Next.js 15 Full Frontend (`web/`):** Build complete responsive App Router views (`375px` mobile + `1280px` desktop) using `@supabase/ssr`, per-request `makeQueryClient()`, Zod validation, loading skeletons, empty states, and actionable error toasts. Verify `web/vercel.json` and `web/Dockerfile`.
6. **Phase 6 — Self-Healing Iron Gate & Security Review:** Run `python verify_system.py` (`pytest`, `npm run typecheck`, `npm run build`), plus `/code-review`, `security-review`, and `adversarial-qa-pre-push` gates; auto-fix every failure until exit code `0`.
7. **Phase 7 — Public GitHub Push, Live Cloud Provisioning & Complete Delivery:**
   - **Pre-Push Security Check:** Verify `.gitignore` excludes all `.env*` secrets and confirm Phase 6 passed cleanly. Never commit secrets, force-push, or wipe unrelated live projects.
   - **GitHub (`gh` + `git`):** Commit on `main` and create/push a **public** repository (`gh repo create <project-slug> --public --source=. --remote=origin --push`, or push cleanly to `origin/main` when updating an existing repo).
   - **Supabase (`supabase_mcp`):** Create (or non-destructively update target) live Supabase project (`create_project`), push `schema.sql` (`apply_migration`), verify RLS/security advisors (`get_advisors`), and fetch public `Project URL` + publishable `anon` key (`get_project_url`, `get_publishable_keys`).
   - **Vercel (`vercel-plugin_vercel` MCP):** Link the public GitHub repo (`create_git_project`, `rootDirectory="web"`, `deploy=false` first so exact `.vercel.app` origin is known).
   - **Render (`render` CLI):** Create or edit the Python FastAPI web service (`render services create` / `render services update`, `root-directory backend`, `/health` check) injecting non-secret env vars (`PYTHON_VERSION`, `SUPABASE_URL`, exact Vercel `ALLOWED_ORIGINS`). *(If `render` CLI is unauthenticated locally, finish GitHub + Supabase + Vercel and document the single `render login` / command in `DEPLOYMENT_READY.md`.)*
   - **Wire Vercel Env & Deploy:** Inject `NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, and `NEXT_PUBLIC_BACKEND_URL` via `create_project_env`, trigger `create_deployment`, and verify live health/URLs.
   - **Secret-Addition Handoff:** Builder adds private secrets (`SUPABASE_KEY`, `SUPABASE_JWT_SECRET`, `OPENAI_API_KEY`, etc.) directly in Render/Supabase/Vercel dashboards — list exact env variable names and dashboard URLs in `DEPLOYMENT_READY.md` alongside `FDE_BRIEF.md` and `progress-tracker.md`.
