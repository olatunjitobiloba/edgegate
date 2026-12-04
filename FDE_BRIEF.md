# EdgeGate — Forward Deployed Engineer (FDE) Brief

## 1. Executive Summary
**EdgeGate** is a Hybrid AI Routing Simulator & Small-Model Tool-Calling Evaluation Harness. It enables AI engineering teams to stress-test small quantized models (0.5B–4B) against cloud fallbacks on their exact JSON Schema Draft-07 tool contracts before production deployment—catching silent `HALLUCINATED_SUCCESS` failures ("Done!" with zero tool calls) and compiling a signed `edgegate-policy.json` with drop-in Python/TypeScript router snippets.

## 2. Architecture & Security Posture
- **Frontend (`web/`)**: Next.js 15 App Router + Tailwind v4 + TanStack Query. Loads the pre-computed RunAnywhere RCLI benchmark (`GET /v1/presets/runanywhere-rcli`) in <30 seconds with zero setup, and runs zero-LLM Pareto sweeps interactively.
- **Backend (`backend/`)**: Python 3.11 FastAPI + Pydantic v2 + `jsonschema` + `cryptography`.
  - **Deterministic Grading**: 7 verdicts (`PASS`, `HALLUCINATED_SUCCESS`, `WRONG_TOOL`, `SCHEMA_VIOLATION`, `ARG_MISMATCH`, `PROMPT_INJECTION_BREACH`, `TIMEOUT_ERROR`) with 0% judge drift.
  - **Bounded Failure Modes**: `max_repairs=1`, `max_fallbacks=1`, `local_timeout=6s`, `cloud_timeout=15s`, `asyncio.Semaphore(5)`.
  - **Security**: Fail-closed HS256 Supabase JWT verification, per-tenant sliding-window rate limiting, SSRF DNS/IPv4/IPv6 blocking (RFC1918, loopback, link-local, cloud metadata `169.254.169.254`), Fernet-encrypted BYOK credentials, and secret-scrubbed structured JSON logs.
- **Database (`schema.sql`)**: Supabase PostgreSQL with strict `TO authenticated` RLS on `projects`, `provider_credentials` (write-only), `test_cases`, `eval_runs`, `eval_jobs` (partial index for `FOR UPDATE SKIP LOCKED`), `eval_traces`, `exported_policies`, and `ai_runs`.

## 3. Verification Evidence
- `python verify_system.py` passed cleanly:
  - `pytest` (6/6 tests: health/metrics, public RunAnywhere preset, JWT fail-closed, 7-verdict deterministic grader, SSRF + Fernet encryption, end-to-end eval/simulate/policy export)
  - `npm run typecheck` (`tsc --noEmit`)
  - `npm run build` (`next build`)
