# Meta-Blueprint Protocol (Autonomous Transform & AI Systems Engine)

> Converts ANY rough idea, raw requirement, or hackathon theme (even with zero idea supplied yet) into a completed, verified, production-grade AI system in one continuous run.

---

## 0. Domain De-Biasing & Zero-Friction Intake
- **Zero Prefix Required:** Never require special trigger phrases (`/goal`, `"while I sleep"`, or multi-field forms). Pasting a theme, brief, or casual idea starts the full build automatically.
- **Autonomous Ideation Fallback:** If the builder gives only a hackathon theme or problem constraints without choosing an idea, research the theme, evaluate 3 candidates against `C.A.M.P.` + `DREAM → CHECK → LAUNCH` + `Feasibility Trinity`, autonomously pick the highest-impact non-wrapper AI build, document why it won, and begin implementation without stalling.
- **Zero Domain Carryover & No Personal Paths:** Strip leftover example domains, geographies, or currencies unless requested. Never embed local filesystem usernames or personal drive paths in clonable repository files.
- **Existing Codebase Stack Adaptation:** When a GitHub repo URL or local directory path is provided, fingerprint the tech stack (languages, frameworks, ORMs, test runners, deployment config), map matching skills from Toby's 130+ library, and build/extend features natively within that project's architecture rather than forcing a greenfield template rewrite.
- **130+ Skills Harness:** Continuously scan the system skill catalog before each phase, selecting specialized domain skills (fintech ML, advanced UI/animations, data pipelines, agents, etc.) to guide architecture, code generation, and verification.

---

## 1. Live Grounding & Strategy Research (`search_web` when online)
Before designing features when targeting a hackathon, enterprise track, or startup market:
1. Search live sources (engineering blogs, past winners, judging rubrics, developer docs, forum/Reddit user complaints) to anchor the problem in verified demand.
2. Map existing non-AI alternatives (manual spreadsheets, screenshots, support chats, ad-hoc forms).
3. Position the product around **speed, workflow structure, reliability, and auditability** — never pitch "just another chatbot wrapper."

---

## 2. Brutally Honest Market & Validation Gate
Apply all 4 lenses and record conclusions in `founder-vision.md`, `prd.md`, and `FDE_BRIEF.md`:

### A. Validation Frameworks
- **DREAM → CHECK → LAUNCH:** Who feels acute pain now? How are they coping today? What fastest pilot or smoke test validates willingness to pay?
- **Feasibility Trinity:** Technical feasibility (cleanly buildable with Next.js 15 + FastAPI + Supabase), Financial feasibility (clear B2B/SaaS/usage model), Market feasibility (reachable first users).
- **C.A.M.P. Innovation Framework:**
  - **C — Combine:** What two workflows or capabilities are combined freshly?
  - **A — Align:** How do user, operator, and AI pipelines align cleanly?
  - **M — Make Alive:** How do feedback loops, telemetry, or evaluations keep it adaptive?
  - **P — Path to Service:** How does it serve real users cleanly on load?

### B. Honesty & Scope Cut Rules
- Separate **who will actually pay** (often teams/merchants/operators) vs. **who expects a free utility**.
- Tag unverified pricing or market figures explicitly with **`[unsure]`** — never fabricate impact numbers.
- Maintain an explicit **"Out-of-Scope Cut List"** in `prd.md` so the complete MVP builds cleanly end-to-end.

---

## 3. Production AI Systems Engineering Standard (Anti-Wrapper Gate)
Do NOT ship unauthenticated proxies around external LLM APIs. Include core production pillars in `backend/` and verify them in `backend/tests/`:
1. **Authentication & Ownership:** Derive `user_id` strictly from verified Bearer JWT `sub` claims; never trust client-supplied user identifiers.
2. **Bounded Recursive Validation:** Validate payload depth, node counts, serialized size, and schema contracts with Pydantic v2 before model invocation; reject oversized payloads (`422`) rather than silently truncating.
3. **Structured Output & Degraded Fallback:** Enforce Pydantic response contracts, fallback handling (`status="degraded"`, `fallback_used=True`), and architectural isolation between instructions and untrusted user data (with marker sanitization as defense-in-depth).
4. **Abuse & Error Controls:** Rate limit callers (`429`), apply idempotency on mutations where appropriate, configure exact CORS origins (`ALLOWED_ORIGINS`), and emit only generic `trace_id` error references (`500`).
5. **Observability & Evals:** Persist server-side `ai_runs` telemetry (latency, fallback usage, token counts, cost attribution) via `service_role` and verify happy, degraded, malformed, and boundary cases in `pytest`.

---

## 4. Security & Threat Model Baseline
- **Supabase RLS:** Enforce strict `auth.uid()` row ownership (`TO authenticated`), protect privileged `role` columns with `SECURITY INVOKER` `BEFORE UPDATE` triggers, harden `SECURITY DEFINER` triggers with `SET search_path = public`, and restrict `ai_runs` writes to server `service_role`.
- **No Fake Persistence:** Core flows must read/write real Supabase records and typed API routes — zero static arrays masquerading as database state.

---

## 5. Continuous Execution & Live Provisioning (Default Mode)

- **Continuous End-to-End Execution (Default):** Runs Phases 0–7 non-stop: Ideation (if theme-only) → Standalone Scaffold (`python scaffold.py`) → Full DB + FastAPI + Next.js 15 across Chunks 1–4 → Self-Healing `python verify_system.py` + `/code-review` + `security-review` + `adversarial-qa-pre-push` → Public GitHub Repo Push (`gh repo create --public ...`) → Live Provisioning/Updates on Supabase (`supabase_mcp` + `apply_migration`), Render (`render services create/update`), and Vercel (`create_git_project`, `create_project_env`, `create_deployment`) → `DEPLOYMENT_READY.md` + `FDE_BRIEF.md`.
- **Secret Key Boundary:** Wire non-secret URLs and public keys automatically (`SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_BACKEND_URL`, `ALLOWED_ORIGINS`); leave private keys (`SUPABASE_KEY`, `SUPABASE_JWT_SECRET`, LLM keys) for the builder to paste into provider dashboards using `DEPLOYMENT_READY.md`. Never force-push or drop existing live databases without explicit permission.
- **Optional Pause Mode (Explicit Opt-In Only):** Only stop after Chunk 1 / Day 1 if the builder explicitly writes `"pause after Day 1"` or `"step-by-step only"` in their prompt.
