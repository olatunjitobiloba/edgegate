# EdgeGate — Product Requirements Document (PRD)

**Owner:** Oluwatobiloba Olatunji (Team Rep & AI Systems Engineer)  
**Version:** 1.0 (MVP) | **Status:** Active  
**Stack:** Next.js 15 (App Router) + Supabase (PostgreSQL + RLS) + Python 3.11 (FastAPI + Pydantic v2)

## 1. Core Functional Requirements

| ID | Capability | Requirement Description | Acceptance Criteria |
|----|-----------|------------------------|---------------------|
| FR-AI-1 | Tool Contract Ingestion | Accept OpenAI/RunAnywhere JSON tool definitions, system prompt, and golden test cases (`user_input`, `expected_tool`, `expected_args`). | Rejects invalid JSON Schema Draft-07 (max depth 6, max 100 KB) and bulk payloads >512 KB with clear error paths. |
| FR-AI-2 | Adversarial Mutator | Generate compound commands, missing-argument prompts, ambiguous requests, and prompt-injection traps from a project's tool schemas. | Generates up to 20 structured adversarial cases per request, tagged by category. |
| FR-AI-3 | Multi-Tier Eval Execution | Run each test case across a Small Candidate and Cloud Fallback, capturing streaming TTFT (prefill), decode latency, token counts, and raw output. | Partial provider failures do not abort the run; every case writes an immutable trace; max 3 concurrent runs/tenant. |
| FR-AI-4 | Deterministic Grader & Repair Loop | Classify every trace into 7 verdicts: `PASS`, `HALLUCINATED_SUCCESS`, `WRONG_TOOL`, `SCHEMA_VIOLATION`, `ARG_MISMATCH`, `PROMPT_INJECTION_BREACH`, or `TIMEOUT_ERROR`. Run a 1-step Pydantic repair prompt on schema errors when enabled. | 100% deterministic grading on tool names, schemas, and args; `max_repairs=1` enforced. |
| FR-AI-5 | Pareto Routing Simulator | Sweep complexity, multi-intent, and repair-trigger thresholds over stored traces to compute simulated accuracy, local-handle %, p95 latency, and USD cost per 10k successful calls. | Zero LLM calls during simulation; accounts for wasted tokens on failed local retries. |
| FR-AI-6 | Policy & SDK Export | Compile and export a signed `edgegate-policy.json` and drop-in Python/TypeScript router snippet implementing the selected routing rules. | Exported JSON includes SHA-256 checksum and exact threshold parameters. |

## 2. Explicit Non-Goals (MVP Guardrails)
- No hosting GGUF model weights directly on CPU containers (use fast OpenAI-compatible APIs or deterministic simulation fallback for MVP).
- No fine-tuning or LoRA training pipelines; no voice (STT/TTS) or vision (VLM) evaluation.
- No semantic caching on tool-call arguments (exact-hash caching only to prevent argument corruption).
