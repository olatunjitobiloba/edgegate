"""Signed edgegate-policy.json compiler and Python/TypeScript router snippet generator."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from uuid import UUID

from app.schemas import PolicyExportRequest, PolicyExportResponse


def compile_policy_export(
    run_id: UUID,
    request: PolicyExportRequest,
) -> PolicyExportResponse:
    """Compile a canonical SHA-256 signed routing policy and drop-in Python/TS snippets."""
    policy_core = {
        "schema_version": "edgegate.policy.v1",
        "run_id": str(run_id),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "models": {
            "local_candidate": request.local_model,
            "cloud_fallback": request.cloud_model,
        },
        "thresholds": {
            "complexity_threshold": request.complexity_threshold,
            "route_multi_intent_to_cloud": request.route_multi_intent_to_cloud,
            "repair_enabled": request.repair_enabled,
        },
        "bounds": {
            "max_repairs": 1,
            "max_fallbacks": 1,
            "local_timeout_s": 6,
            "cloud_timeout_s": 15,
        },
    }

    canonical = json.dumps(policy_core, sort_keys=True, separators=(",", ":")).encode("utf-8")
    checksum = hashlib.sha256(canonical).hexdigest()
    policy_json = {**policy_core, "sha256_checksum": checksum}

    python_snippet = f'''# EdgeGate Drop-In Hybrid Router (SHA-256: {checksum[:16]}...)
def select_tier(complexity_score: float, is_multi_intent: bool) -> str:
    """Route to '{request.local_model}' or fall back to '{request.cloud_model}'."""
    if {str(request.route_multi_intent_to_cloud)} and is_multi_intent:
        return "{request.cloud_model}"
    if complexity_score <= {request.complexity_threshold}:
        return "{request.local_model}"
    return "{request.cloud_model}"
'''

    ts_snippet = f'''// EdgeGate Drop-In Hybrid Router (SHA-256: {checksum[:16]}...)
export function selectTier(complexityScore: number, isMultiIntent: boolean): string {{
  if ({str(request.route_multi_intent_to_cloud).lower()} && isMultiIntent) {{
    return "{request.cloud_model}";
  }}
  if (complexityScore <= {request.complexity_threshold}) {{
    return "{request.local_model}";
  }}
  return "{request.cloud_model}";
}}
'''

    return PolicyExportResponse(
        run_id=run_id,
        sha256_checksum=checksum,
        policy_json=policy_json,
        python_snippet=python_snippet,
        ts_snippet=ts_snippet,
    )
