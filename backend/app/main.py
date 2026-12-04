"""EdgeGate FastAPI AI Systems & Eval Engine."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import time
from typing import Any
from uuid import UUID

from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware

from app.exporter import compile_policy_export
from app.mutator import generate_adversarial_cases
from app.presets import PRESET_RUN_ID, get_runanywhere_rcli_preset
from app.runner import execute_eval_run
from app.schemas import (
    AdversarialGenerateRequest,
    BulkTestCasesRequest,
    EvalRunCreate,
    EvalRunOut,
    EvalTraceOut,
    PolicyExportRequest,
    PolicyExportResponse,
    ProjectCreate,
    ProjectOut,
    ProviderCredentialOut,
    ProviderCredentialUpsert,
    SimulateRequest,
    SimulateResponse,
    TestCaseOut,
)
from app.security import (
    encrypt_api_key,
    enforce_public_rate_limit,
    get_current_user_id,
    rate_limit_dependency,
    scrub_secrets,
    validate_provider_url_ssrf,
)
from app.simulator import simulate_routing
from app.store import store

load_dotenv()

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format="%(message)s")
logger = logging.getLogger("edgegate.api")


def _log_json(event: str, **fields: Any) -> None:
    payload = {"event": event, "ts": time.time(), **fields}
    logger.info(scrub_secrets(json.dumps(payload, default=str)))


def _parse_allowed_origins(raw: str) -> list[str]:
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    return [origin for origin in origins if origin != "*"]


app = FastAPI(
    title=os.getenv("APP_NAME", "EdgeGate AI Systems & Eval Engine"),
    version="1.0.0",
    description="Hybrid AI Routing Simulator & Small-Model Tool-Calling Evaluation Harness",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_allowed_origins(os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")),
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "If-None-Match"],
)

_metrics = {"requests_total": 0, "eval_runs_enqueued": 0, "simulations_run": 0}


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service liveness metadata for Render / HF Spaces health probes."""
    return {"status": "healthy", "service": app.title, "version": app.version}


@app.get("/metrics")
def get_metrics() -> dict[str, Any]:
    """Return lightweight operational metrics."""
    return {**_metrics, "active_runs": sum(1 for r in store.eval_runs.values() if r["status"] in ("queued", "running"))}


@app.get("/v1/presets/runanywhere-rcli")
def get_preset_runanywhere() -> dict[str, Any]:
    """Public read-only pre-computed RunAnywhere benchmark (no auth required, 5-min TTL)."""
    enforce_public_rate_limit("presets", max_requests=120, window_seconds=60)
    _metrics["requests_total"] += 1
    return get_runanywhere_rcli_preset()


@app.post("/v1/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    body: ProjectCreate,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user_id: UUID = Depends(rate_limit_dependency("projects", max_requests=20)),
) -> ProjectOut:
    """Create a tool-contract project; validates JSON Schema Draft-07 (max depth 6, <=100 KB)."""
    _metrics["requests_total"] += 1
    rec = store.create_project(
        owner_id=user_id,
        name=body.name,
        target_sdk=body.target_sdk,
        system_prompt=body.system_prompt,
        tool_schemas=[t.model_dump() for t in body.tool_schemas],
        idempotency_key=idempotency_key,
    )
    _log_json("project_created", project_id=rec["id"], owner_id=str(user_id))
    return ProjectOut(**rec)


@app.get("/v1/projects", response_model=list[ProjectOut])
def list_projects(user_id: UUID = Depends(get_current_user_id)) -> list[ProjectOut]:
    """List projects owned by the authenticated user."""
    _metrics["requests_total"] += 1
    return [ProjectOut(**p) for p in store.list_projects(user_id)]


@app.post("/v1/projects/{project_id}/cases/bulk", response_model=list[TestCaseOut], status_code=status.HTTP_201_CREATED)
def bulk_insert_cases(
    project_id: UUID,
    body: BulkTestCasesRequest,
    user_id: UUID = Depends(rate_limit_dependency("cases_bulk", max_requests=10)),
) -> list[TestCaseOut]:
    """Bulk insert golden or custom test cases (max 200 cases, <=512 KB)."""
    _metrics["requests_total"] += 1
    project = store.get_project(user_id, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    inserted = store.add_test_cases(
        owner_id=user_id,
        project_id=project_id,
        cases=[c.model_dump() for c in body.cases],
    )
    return [TestCaseOut(**c) for c in inserted]


@app.get("/v1/projects/{project_id}/cases", response_model=list[TestCaseOut])
def list_project_cases(
    project_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
) -> list[TestCaseOut]:
    """List test cases for an owned project."""
    project = store.get_project(user_id, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    return [TestCaseOut(**c) for c in store.list_test_cases(user_id, project_id)]


@app.post("/v1/projects/{project_id}/cases/adversarial", response_model=list[TestCaseOut], status_code=status.HTTP_201_CREATED)
def generate_project_adversarial_cases(
    project_id: UUID,
    body: AdversarialGenerateRequest,
    user_id: UUID = Depends(rate_limit_dependency("cases_adversarial", max_requests=5)),
) -> list[TestCaseOut]:
    """Generate compound, missing_arg, ambiguous, and prompt_injection cases (max 20/call)."""
    _metrics["requests_total"] += 1
    project = store.get_project(user_id, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    generated = generate_adversarial_cases(
        tool_schemas=project["tool_schemas"],
        count=body.count,
        categories=body.categories,
    )
    inserted = store.add_test_cases(
        owner_id=user_id,
        project_id=project_id,
        cases=[c.model_dump() for c in generated],
    )
    _log_json("adversarial_cases_generated", project_id=str(project_id), count=len(inserted))
    return [TestCaseOut(**c) for c in inserted]


@app.post("/v1/providers", response_model=ProviderCredentialOut, status_code=status.HTTP_201_CREATED)
def upsert_provider_credential(
    body: ProviderCredentialUpsert,
    user_id: UUID = Depends(rate_limit_dependency("providers", max_requests=20)),
) -> ProviderCredentialOut:
    """Store write-only BYOK provider credentials after SSRF DNS/IP validation and Fernet encryption."""
    try:
        safe_url = validate_provider_url_ssrf(body.base_url, resolve_dns=True)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    encrypted = encrypt_api_key(body.api_key)
    rec = store.upsert_provider(
        owner_id=user_id,
        provider_name=body.provider_name,
        base_url=safe_url,
        encrypted_api_key=encrypted,
    )
    _log_json("provider_upserted", provider_name=body.provider_name, owner_id=str(user_id))
    return ProviderCredentialOut(**rec)


@app.post("/v1/runs", response_model=EvalRunOut, status_code=status.HTTP_202_ACCEPTED)
async def enqueue_eval_run(
    body: EvalRunCreate,
    background_tasks: BackgroundTasks,
    idempotency_key: str = Header(..., alias="Idempotency-Key", min_length=1, max_length=128),
    user_id: UUID = Depends(rate_limit_dependency("runs_create", max_requests=20)),
) -> EvalRunOut:
    """Enqueue an async multi-tier eval run (max 3 concurrent runs/tenant; returns 202 Accepted)."""
    _metrics["requests_total"] += 1
    project = store.get_project(user_id, body.project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    cases = store.list_test_cases(user_id, body.project_id)
    if not cases:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project has no test cases. Add golden or adversarial cases first.",
        )

    if store.count_active_runs(user_id) >= 3:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Max 3 concurrent eval runs per tenant reached.",
        )

    run_rec, is_duplicate = store.create_eval_run(
        owner_id=user_id,
        project_id=body.project_id,
        idempotency_key=idempotency_key,
        local_model=body.local_model,
        cloud_model=body.cloud_model,
        repair_enabled=body.repair_enabled,
    )
    if not is_duplicate:
        _metrics["eval_runs_enqueued"] += 1
        background_tasks.add_task(
            execute_eval_run,
            store=store,
            owner_id=user_id,
            run_id=run_rec["id"],
            project=project,
            cases=cases,
            local_model=body.local_model,
            cloud_model=body.cloud_model,
            repair_enabled=body.repair_enabled,
            provider_name=body.provider_name,
        )
    return EvalRunOut(**run_rec)


@app.get("/v1/runs/{run_id}", response_model=EvalRunOut)
def get_eval_run(
    run_id: UUID,
    request: Request,
    response: Response,
    user_id: UUID = Depends(rate_limit_dependency("runs_poll", max_requests=60)),
) -> EvalRunOut | Response:
    """Poll eval run status and summary metrics with ETag support."""
    run_rec = store.get_eval_run(user_id, run_id)
    if not run_rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Eval run not found.")

    etag = f'"{hashlib.sha256(json.dumps(run_rec, sort_keys=True, default=str).encode()).hexdigest()[:16]}"'
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers={"ETag": etag})
    response.headers["ETag"] = etag
    return EvalRunOut(**run_rec)


@app.get("/v1/runs/{run_id}/traces", response_model=dict[str, Any])
def get_eval_traces(
    run_id: UUID,
    tier: str | None = Query(default=None),
    verdict: str | None = Query(default=None),
    cursor: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=50),
    user_id: UUID = Depends(rate_limit_dependency("runs_traces", max_requests=60)),
) -> dict[str, Any]:
    """Return cursor-paginated traces (limit <= 50) for an eval run."""
    run_rec = store.get_eval_run(user_id, run_id)
    if not run_rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Eval run not found.")

    rows = store.get_traces(user_id, run_id, tier=tier, verdict=verdict)
    page = rows[cursor : cursor + limit]
    next_cursor = cursor + limit if cursor + limit < len(rows) else None
    return {
        "run_id": str(run_id),
        "items": [EvalTraceOut(**r).model_dump(mode="json") for r in page],
        "next_cursor": next_cursor,
        "total": len(rows),
    }


@app.post("/v1/runs/{run_id}/simulate", response_model=SimulateResponse)
def simulate_run_routing(
    run_id: UUID,
    body: SimulateRequest,
    user_id: UUID = Depends(rate_limit_dependency("runs_simulate", max_requests=30)),
) -> SimulateResponse:
    """Deterministic zero-LLM threshold sweep over stored traces; returns Pareto points."""
    _metrics["simulations_run"] += 1
    if run_id == PRESET_RUN_ID:
        traces = get_runanywhere_rcli_preset()["traces"]
        return simulate_routing(run_id, traces, body)

    run_rec = store.get_eval_run(user_id, run_id)
    if not run_rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Eval run not found.")
    traces = store.get_traces(user_id, run_id)
    return simulate_routing(run_id, traces, body)


@app.post("/v1/runs/{run_id}/policy/export", response_model=PolicyExportResponse)
def export_run_policy(
    run_id: UUID,
    body: PolicyExportRequest,
    user_id: UUID = Depends(rate_limit_dependency("policy_export", max_requests=20)),
) -> PolicyExportResponse:
    """Compile and store SHA-256 signed edgegate-policy.json + Python/TS router snippets."""
    if run_id != PRESET_RUN_ID:
        run_rec = store.get_eval_run(user_id, run_id)
        if not run_rec:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Eval run not found.")

    exported = compile_policy_export(run_id, body)
    store.save_exported_policy(user_id, run_id, exported.model_dump(mode="json"))
    _log_json("policy_exported", run_id=str(run_id), checksum=exported.sha256_checksum)
    return exported
