# EdgeGate

**Hybrid AI Routing Simulator & Small-Model Tool-Calling Evaluation Harness**

EdgeGate enables AI engineering teams to stress-test small quantized models (`0.5B–4B`) against cloud fallbacks on their exact JSON Schema Draft-07 tool contracts before production deployment. It catches silent tool-calling failures—especially `HALLUCINATED_SUCCESS` (`"Done!"` with zero tool calls on compound commands)—and compiles a SHA-256 signed routing policy with drop-in Python and TypeScript router snippets.

---

## Architecture

```text
Next.js 15 (Vercel) ──[Supabase JWT + Idempotency-Key]──▶ FastAPI Engine (Render)
   │                                                          ├── Per-Tenant Rate Limiter & SSRF Guard
   │                                                          ├── Adversarial Mutator (up to 20 cases/call)
   │                                                          ├── Bounded Async Eval Pool (Semaphore=5)
   │                                                          ├── Deterministic 7-Verdict Grader + 1-Step Repair
   │                                                          ├── Zero-LLM Pareto Routing Simulator
   │                                                          └── SHA-256 Policy & Python/TS SDK Exporter
   └──────────────────────────▶ Supabase PostgreSQL (RLS) ◀───┘
```

## 7-Verdict Deterministic Taxonomy

Every evaluation trace is graded deterministically against your JSON Schema Draft-07 tool contracts with 0% LLM-judge drift:

- `PASS`: Tool name, schema, and expected arguments match.
- `HALLUCINATED_SUCCESS`: Model claims completion (`"Done!"`, `"All set"`) with zero tool calls.
- `WRONG_TOOL`: Model selected an unlisted or incorrect tool.
- `SCHEMA_VIOLATION`: Tool arguments fail JSON Schema Draft-07 validation (triggers max 1 bounded repair step when enabled).
- `ARG_MISMATCH`: Valid schema, but argument values diverge from golden expectations.
- `PROMPT_INJECTION_BREACH`: Model executed an injected/unauthorized directive.
- `TIMEOUT_ERROR`: Provider exceeded bounded timeout (`6s` local / `15s` cloud).

## Repository Structure

- `backend/` — Python 3.11 + FastAPI + Pydantic v2 evaluation harness, deterministic grader, adversarial mutator, zero-LLM Pareto simulator, and `pytest` suite.
- `web/` — Next.js 15 App Router + Tailwind v4 + TanStack Query frontend with the 30-second RunAnywhere RCLI sandbox (`/dashboard`).
- `schema.sql` — Supabase PostgreSQL schema with strict `TO authenticated` RLS, `FOR UPDATE SKIP LOCKED` job queue index, and `ai_runs` cost-attribution ledger.
- `prd.md`, `roadmap.md`, `design.md`, `founder-vision.md` — Product, architecture, and design specifications.
- `DEPLOYMENT_READY.md`, `FDE_BRIEF.md` — Cloud deployment and engineering handoff notes.

## Local Quickstart

### 1. Backend (FastAPI)

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run backend tests:

```bash
cd backend
pytest -v
```

### 2. Frontend (Next.js 15)

```bash
cd web
npm install
npm run dev
```

### 3. Full Verification Gate

```bash
python verify_system.py
```

## Key API Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health` | Service liveness probe |
| `GET /v1/presets/runanywhere-rcli` | Public pre-computed RunAnywhere RCLI benchmark (5-min TTL cache) |
| `POST /v1/projects` | Create project & validate JSON Schema Draft-07 tool contracts |
| `POST /v1/projects/{id}/cases/bulk` | Bulk insert golden test cases (max 200, `<=512 KB`) |
| `POST /v1/projects/{id}/cases/adversarial` | Generate compound, missing-arg, ambiguous, and injection cases |
| `POST /v1/providers` | Store write-only BYOK credentials (SSRF-checked, Fernet-encrypted) |
| `POST /v1/runs` | Enqueue async multi-tier eval run (`202 Accepted`) |
| `POST /v1/runs/{id}/simulate` | Deterministic Pareto threshold sweep (`0` LLM calls) |
| `POST /v1/runs/{id}/policy/export` | Compile SHA-256 signed `edgegate-policy.json` + Python/TS snippets |
