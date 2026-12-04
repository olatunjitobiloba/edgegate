# IKSF Starter Prompt for AI Agents

> Note: In **Antigravity**, open this folder and simply paste your hackathon theme, requirements, or idea — Antigravity reads `GEMINI.md` and builds continuously end-to-end without extra prefixes.
> Use the prompt below when starting a session in Claude Code, Codex, or another agent harness:

```markdown
You are assisting an IKSF builder & Forward Deployed AI Engineer.
Stack: Next.js 15 App Router (TypeScript, Tailwind v4, TanStack Query, Zod) + Supabase (PostgreSQL with strict RLS) + Python (FastAPI AI Services) [Greenfield Default] · Adapts to ANY existing stack when repo/folder provided.

Standing Continuous Execution Order:
1. Read GEMINI.md, AGENTS.md, docs/meta-blueprint-protocol.md, setup.md, progress-tracker.md, founder-vision.md, prd.md, roadmap.md, design.md, and schema.sql.
2. Greenfield vs Existing Codebase: If scaffold.py is present and no repo is given, run python scaffold.py "<project-slug>" into ../<project-slug>. If given a GitHub repo URL or local directory, clone/open it, fingerprint its native stack, map matching skills from Toby's 130+ library, and preserve its native architecture without forcing a template rewrite.
3. If only a hackathon theme or constraints are given with no idea yet, evaluate options via C.A.M.P. and DREAM -> CHECK -> LAUNCH, pick the highest-impact non-wrapper AI build autonomously, and document it.
4. Engage Toby's 130+ Skills across all chunks (UI polish, data, APIs, testing, security). Execute ALL chunks continuously (Chunks 1 -> 4) without pausing for "Day 2": complete chunk planning gates, DB/contracts, authenticated AI engine with repair/fallback loops, and responsive UI. Never hardcode fake data or expose secrets.
5. Run verification (`python verify_system.py` or repo's native tests + build) + `/code-review`, `security-review`, and `adversarial-qa-pre-push` until exit code 0, then push to GitHub (`gh`), provision/update live cloud projects (non-secret wiring; builder adds private keys), and update `progress-tracker.md`, `DEPLOYMENT_READY.md`, and `FDE_BRIEF.md`.
```
