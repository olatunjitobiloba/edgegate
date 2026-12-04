"""Thread-safe repository layer with Supabase PostgREST support and in-memory fallback."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from threading import Lock
from typing import Any
from uuid import UUID, uuid4

try:
    from supabase import Client, create_client
except Exception:  # pragma: no cover
    Client = Any  # type: ignore
    create_client = None


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class EdgeGateStore:
    """Repository supporting Supabase service_role persistence with in-memory fallback."""

    def __init__(self) -> None:
        self._lock = Lock()
        self.projects: dict[str, dict[str, Any]] = {}
        self.project_idempotency: dict[str, str] = {}
        self.providers: dict[str, dict[str, Any]] = {}
        self.test_cases: dict[str, list[dict[str, Any]]] = {}
        self.eval_runs: dict[str, dict[str, Any]] = {}
        self.run_idempotency: dict[str, str] = {}
        self.eval_traces: dict[str, list[dict[str, Any]]] = {}
        self.exported_policies: dict[str, list[dict[str, Any]]] = {}
        self.exact_cache: dict[str, dict[str, Any]] = {}
        self._supabase: Any = None

        url = os.getenv("SUPABASE_URL", "").strip()
        key = os.getenv("SUPABASE_KEY", "").strip()
        if url and key and create_client is not None:
            try:
                self._supabase = create_client(url, key)
            except Exception:
                self._supabase = None

    def create_project(
        self,
        *,
        owner_id: UUID,
        name: str,
        target_sdk: str,
        system_prompt: str,
        tool_schemas: list[dict[str, Any]],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            if idempotency_key:
                idem_key = f"{owner_id}:{idempotency_key}"
                if idem_key in self.project_idempotency:
                    return self.projects[self.project_idempotency[idem_key]]

            pid = str(uuid4())
            record = {
                "id": pid,
                "owner_id": str(owner_id),
                "name": name,
                "target_sdk": target_sdk,
                "system_prompt": system_prompt,
                "tool_schemas": tool_schemas,
                "created_at": _now_iso(),
            }
            self.projects[pid] = record
            self.test_cases[pid] = []
            if idempotency_key:
                self.project_idempotency[f"{owner_id}:{idempotency_key}"] = pid

        if self._supabase is not None:
            try:
                self._supabase.table("projects").insert(record).execute()
            except Exception:
                pass
        return record

    def list_projects(self, owner_id: UUID) -> list[dict[str, Any]]:
        with self._lock:
            return [p for p in self.projects.values() if p["owner_id"] == str(owner_id)]

    def get_project(self, owner_id: UUID, project_id: UUID) -> dict[str, Any] | None:
        with self._lock:
            proj = self.projects.get(str(project_id))
            if proj and proj["owner_id"] == str(owner_id):
                return proj
            return None

    def upsert_provider(
        self,
        *,
        owner_id: UUID,
        provider_name: str,
        base_url: str,
        encrypted_api_key: bytes,
    ) -> dict[str, Any]:
        key = f"{owner_id}:{provider_name}"
        with self._lock:
            existing = self.providers.get(key)
            rec_id = existing["id"] if existing else str(uuid4())
            record = {
                "id": rec_id,
                "owner_id": str(owner_id),
                "provider_name": provider_name,
                "base_url": base_url,
                "encrypted_api_key": encrypted_api_key,
                "created_at": _now_iso(),
            }
            self.providers[key] = record
            return {
                "id": rec_id,
                "provider_name": provider_name,
                "base_url": base_url,
                "configured": True,
            }

    def get_provider(self, owner_id: UUID, provider_name: str) -> dict[str, Any] | None:
        with self._lock:
            return self.providers.get(f"{owner_id}:{provider_name}")

    def add_test_cases(
        self,
        *,
        owner_id: UUID,
        project_id: UUID,
        cases: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        inserted: list[dict[str, Any]] = []
        with self._lock:
            bucket = self.test_cases.setdefault(str(project_id), [])
            for c in cases:
                rec = {
                    "id": str(uuid4()),
                    "project_id": str(project_id),
                    "owner_id": str(owner_id),
                    "category": c["category"],
                    "user_input": c["user_input"],
                    "expected_tool": c.get("expected_tool"),
                    "expected_args": c.get("expected_args", {}),
                    "complexity_score": float(c.get("complexity_score", 0.3)),
                    "is_multi_intent": bool(c.get("is_multi_intent", False)),
                    "created_at": _now_iso(),
                }
                bucket.append(rec)
                inserted.append(rec)

        if self._supabase is not None and inserted:
            try:
                self._supabase.table("test_cases").insert(inserted).execute()
            except Exception:
                pass
        return inserted

    def list_test_cases(self, owner_id: UUID, project_id: UUID) -> list[dict[str, Any]]:
        with self._lock:
            return [c for c in self.test_cases.get(str(project_id), []) if c["owner_id"] == str(owner_id)]

    def count_active_runs(self, owner_id: UUID) -> int:
        with self._lock:
            return sum(
                1
                for r in self.eval_runs.values()
                if r["owner_id"] == str(owner_id) and r["status"] in ("queued", "running")
            )

    def create_eval_run(
        self,
        *,
        owner_id: UUID,
        project_id: UUID,
        idempotency_key: str,
        local_model: str,
        cloud_model: str,
        repair_enabled: bool,
    ) -> tuple[dict[str, Any], bool]:
        idem = f"{owner_id}:{idempotency_key}"
        with self._lock:
            if idem in self.run_idempotency:
                existing_id = self.run_idempotency[idem]
                return self.eval_runs[existing_id], True

            rid = str(uuid4())
            record = {
                "id": rid,
                "project_id": str(project_id),
                "owner_id": str(owner_id),
                "idempotency_key": idempotency_key,
                "status": "queued",
                "local_model": local_model,
                "cloud_model": cloud_model,
                "repair_enabled": repair_enabled,
                "summary_metrics": {"total_cases": 0, "completed_cases": 0, "verdict_counts": {}},
                "created_at": _now_iso(),
            }
            self.eval_runs[rid] = record
            self.run_idempotency[idem] = rid
            self.eval_traces[rid] = []
            return record, False

    def update_eval_run(self, run_id: str, status: str, summary_metrics: dict[str, Any]) -> None:
        with self._lock:
            if run_id in self.eval_runs:
                self.eval_runs[run_id]["status"] = status
                self.eval_runs[run_id]["summary_metrics"] = summary_metrics

    def get_eval_run(self, owner_id: UUID, run_id: UUID) -> dict[str, Any] | None:
        with self._lock:
            run = self.eval_runs.get(str(run_id))
            if run and run["owner_id"] == str(owner_id):
                return run
            return None

    def append_trace(self, run_id: str, trace: dict[str, Any]) -> None:
        with self._lock:
            self.eval_traces.setdefault(run_id, []).append(trace)

    def get_traces(
        self,
        owner_id: UUID,
        run_id: UUID,
        tier: str | None = None,
        verdict: str | None = None,
    ) -> list[dict[str, Any]]:
        with self._lock:
            run = self.eval_runs.get(str(run_id))
            if not run or run["owner_id"] != str(owner_id):
                return []
            rows = list(self.eval_traces.get(str(run_id), []))
            if tier:
                rows = [r for r in rows if r["tier"] == tier]
            if verdict:
                rows = [r for r in rows if r["verdict"] == verdict]
            return rows

    def save_exported_policy(self, owner_id: UUID, run_id: UUID, export_record: dict[str, Any]) -> None:
        with self._lock:
            self.exported_policies.setdefault(str(run_id), []).append(
                {**export_record, "owner_id": str(owner_id)}
            )

    def log_ai_run(self, owner_id: UUID, trace_id: str, workflow: str, model_name: str, status_val: str, latency_ms: int, token_count: int, cost_usd: float) -> None:
        if self._supabase is not None:
            try:
                self._supabase.table("ai_runs").insert(
                    {
                        "user_id": str(owner_id),
                        "trace_id": trace_id,
                        "workflow": workflow,
                        "model_name": model_name,
                        "status": status_val,
                        "latency_ms": latency_ms,
                        "token_count": token_count,
                        "estimated_cost_usd": cost_usd,
                    }
                ).execute()
            except Exception:
                pass


store = EdgeGateStore()
