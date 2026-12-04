# Code Standards

## Frontend (Next.js 15 / TypeScript)
- Strict TypeScript (`tsc --noEmit` must pass with 0 errors).
- Validate external payloads and forms with `zod`.
- Use TanStack Query for server state and Supabase SSR (`@supabase/ssr`) for auth.
- Keep components focused and small; include explicit loading, empty, and actionable error states.

## Backend (Python / FastAPI)
- Follow PEP 8 formatting with explicit Python type hints everywhere.
- Validate all request/response contracts with Pydantic v2 `BaseModel`.
- Never concatenate strings into SQL queries or leak raw stack traces to API callers.
- Write `pytest` tests for every endpoint, failure path, and schema repair fallback.
