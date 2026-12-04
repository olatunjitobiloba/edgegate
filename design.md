# EdgeGate — UI/UX & System Design Specification

## Design Philosophy (`impeccable-design`)
- **Precision Telemetry Aesthetic**: Crisp slate/zinc surfaces, 1px hairline borders (`border-slate-200`), zero card-in-card nesting, high-density tabular metrics with monospace figures (`font-mono tabular-nums`).
- **Color Hierarchy**:
  - Primary neutral: `slate-950` / `slate-900`
  - Secondary copy: `slate-600`
  - Semantic verdicts:
    - `PASS`: Emerald (`emerald-700` / `emerald-50`)
    - `HALLUCINATED_SUCCESS`: Rose (`rose-700` / `rose-50`)
    - `SCHEMA_VIOLATION` / `ARG_MISMATCH`: Amber (`amber-700` / `amber-50`)
    - `WRONG_TOOL` / `PROMPT_INJECTION_BREACH` / `TIMEOUT_ERROR`: Red (`red-700` / `red-50`)
- **Responsive Breakpoints**:
  - Verified at `375px` mobile (stacked panels, horizontal-scroll tables) and `1280px` desktop (split simulator + trace inspector).
- **Zero-Setup 30-Second Evaluator Flow**:
  - `/dashboard` loads the pre-computed RunAnywhere RCLI benchmark immediately without requiring login, while authenticated users can create custom projects, generate adversarial cases, and trigger live eval runs.
