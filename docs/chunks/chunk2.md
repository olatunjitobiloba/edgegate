# Chunk 2: FastAPI AI Harness, Deterministic Grader & Security Controls
- [ ] `backend/app/security.py`: Supabase HS256 JWT auth, sliding-window rate limiter, SSRF DNS/IPv4/IPv6 blocker (RFC1918, loopback, link-local, metadata), Fernet key encryption
- [ ] `backend/app/schemas.py`: Pydantic v2 models + JSON Schema Draft-07 validator (max depth 6, max 100 KB, bulk <= 512 KB, max 200 cases)
- [ ] `backend/app/grader.py`: 7-verdict deterministic grader (`PASS`, `HALLUCINATED_SUCCESS`, `WRONG_TOOL`, `SCHEMA_VIOLATION`, `ARG_MISMATCH`, `PROMPT_INJECTION_BREACH`, `TIMEOUT_ERROR`) + 1-step Pydantic repair prompt builder
- [ ] `backend/app/mutator.py`: Adversarial case generator (`compound`, `missing_arg`, `ambiguous`, `prompt_injection`, up to 20 cases)
- [ ] `backend/app/presets.py`: Pre-computed RunAnywhere RCLI benchmark dataset (5-min TTL cache)
