# EdgeGate — Engineering Roadmap

## Phase 1: Foundation & Database Schema (Chunk 1)
- Standalone repo isolation (`C:\Dev\edgegate`)
- Supabase PostgreSQL schema (`profiles`, `projects`, `provider_credentials`, `test_cases`, `eval_runs`, `eval_jobs`, `eval_traces`, `exported_policies`, `ai_runs`) with strict RLS, immutable role trigger, and `FOR UPDATE SKIP LOCKED` job queue indexes.

## Phase 2: FastAPI AI Harness & Deterministic Grader (Chunk 2)
- JWT HS256 verification, per-tenant sliding-window rate limiting, SSRF DNS/IP guardrails, Fernet BYOK key encryption.
- JSON Schema Draft-07 validator, Adversarial Mutator, 7-verdict deterministic grader, 1-step Pydantic repair loop, bounded `asyncio.Semaphore(5)` worker pool, exact-hash cache, and public RunAnywhere RCLI preset.

## Phase 3: Pareto Simulator & Policy Export + Next.js 15 UI (Chunk 3)
- Zero-LLM Pareto routing simulator (`POST /v1/runs/{id}/simulate`) and SHA-256 signed policy/SDK exporter (`POST /v1/runs/{id}/policy/export`).
- Next.js 15 App Router landing page (`/`) and interactive EdgeGate Studio (`/dashboard`) with RunAnywhere 30-second sandbox, Pareto curve visualization, trace inspector, and policy exporter.

## Phase 4: Verification, Security Review & Live Provisioning (Chunk 4)
- Comprehensive `pytest` suite (grader, repair loop, SSRF, Pareto math, policy checksum, API contracts).
- `python verify_system.py` (`pytest`, `tsc --noEmit`, `next build`).
- Public GitHub repo, Supabase project + migration + security advisors, Vercel frontend, Render backend, `DEPLOYMENT_READY.md`, and `FDE_BRIEF.md`.
