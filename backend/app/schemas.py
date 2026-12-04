"""Pydantic v2 schemas and JSON Schema Draft-07 validation for EdgeGate."""

from __future__ import annotations

import json
from typing import Any, Literal
from uuid import UUID

from jsonschema import Draft7Validator, SchemaError
from pydantic import BaseModel, Field, field_validator

MAX_SCHEMA_BYTES = 102_400  # 100 KB
MAX_SCHEMA_DEPTH = 6
MAX_BULK_BYTES = 524_288  # 512 KB
MAX_BULK_CASES = 200
MAX_ADVERSARIAL_CASES = 20

VerdictType = Literal[
    "PASS",
    "HALLUCINATED_SUCCESS",
    "WRONG_TOOL",
    "SCHEMA_VIOLATION",
    "ARG_MISMATCH",
    "PROMPT_INJECTION_BREACH",
    "TIMEOUT_ERROR",
]

CaseCategory = Literal["golden", "compound", "missing_arg", "ambiguous", "prompt_injection"]


def _measure_depth(node: Any, current: int = 1) -> int:
    if isinstance(node, dict):
        if not node:
            return current
        return max(_measure_depth(v, current + 1) for v in node.values())
    if isinstance(node, list):
        if not node:
            return current
        return max(_measure_depth(item, current + 1) for item in node)
    return current


class ToolFunctionSchema(BaseModel):
    name: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_\-]+$")
    description: str = Field(default="", max_length=1000)
    parameters: dict[str, Any] = Field(default_factory=lambda: {"type": "object", "properties": {}})

    @field_validator("parameters")
    @classmethod
    def validate_draft07(cls, value: dict[str, Any]) -> dict[str, Any]:
        depth = _measure_depth(value)
        if depth > MAX_SCHEMA_DEPTH:
            raise ValueError(f"Tool parameters JSON Schema exceeds max depth {MAX_SCHEMA_DEPTH} (got {depth}).")
        try:
            Draft7Validator.check_schema(value)
        except SchemaError as exc:
            path = ".".join(str(p) for p in exc.path) if exc.path else "root"
            raise ValueError(f"Invalid JSON Schema Draft-07 at {path}: {exc.message}") from exc
        return value


class ToolDefinition(BaseModel):
    type: Literal["function"] = "function"
    function: ToolFunctionSchema


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    target_sdk: Literal["openai", "runanywhere", "ollama", "vllm"] = "openai"
    system_prompt: str = Field(default="You are a precise tool-calling assistant.", max_length=8000)
    tool_schemas: list[ToolDefinition] = Field(..., min_length=1, max_length=50)

    @field_validator("tool_schemas")
    @classmethod
    def validate_total_schema_size(cls, value: list[ToolDefinition]) -> list[ToolDefinition]:
        serialized = json.dumps([t.model_dump() for t in value], separators=(",", ":")).encode("utf-8")
        if len(serialized) > MAX_SCHEMA_BYTES:
            raise ValueError(f"tool_schemas exceeds max serialized size ({MAX_SCHEMA_BYTES} bytes).")
        return value


class ProjectOut(BaseModel):
    id: UUID
    owner_id: UUID
    name: str
    target_sdk: str
    system_prompt: str
    tool_schemas: list[dict[str, Any]]
    created_at: str


class TestCaseInput(BaseModel):
    category: CaseCategory = "golden"
    user_input: str = Field(..., min_length=1, max_length=4000)
    expected_tool: str | None = Field(default=None, max_length=64)
    expected_args: dict[str, Any] = Field(default_factory=dict)
    complexity_score: float = Field(default=0.3, ge=0.0, le=1.0)
    is_multi_intent: bool = False


class BulkTestCasesRequest(BaseModel):
    cases: list[TestCaseInput] = Field(..., min_length=1, max_length=MAX_BULK_CASES)

    @field_validator("cases")
    @classmethod
    def validate_bulk_bytes(cls, value: list[TestCaseInput]) -> list[TestCaseInput]:
        serialized = json.dumps([c.model_dump() for c in value], separators=(",", ":")).encode("utf-8")
        if len(serialized) > MAX_BULK_BYTES:
            raise ValueError(f"Bulk payload exceeds max size ({MAX_BULK_BYTES} bytes).")
        return value


class TestCaseOut(BaseModel):
    id: UUID
    project_id: UUID
    category: CaseCategory
    user_input: str
    expected_tool: str | None
    expected_args: dict[str, Any]
    complexity_score: float
    is_multi_intent: bool
    created_at: str


class AdversarialGenerateRequest(BaseModel):
    count: int = Field(default=8, ge=1, le=MAX_ADVERSARIAL_CASES)
    categories: list[Literal["compound", "missing_arg", "ambiguous", "prompt_injection"]] = Field(
        default_factory=lambda: ["compound", "missing_arg", "ambiguous", "prompt_injection"]
    )


class ProviderCredentialUpsert(BaseModel):
    provider_name: str = Field(..., min_length=1, max_length=64)
    base_url: str = Field(..., min_length=8, max_length=500)
    api_key: str = Field(..., min_length=4, max_length=512)


class ProviderCredentialOut(BaseModel):
    id: UUID
    provider_name: str
    base_url: str
    configured: bool = True


class EvalRunCreate(BaseModel):
    project_id: UUID
    local_model: str = Field(default="qwen2.5-1.5b-instruct-q4", min_length=1, max_length=120)
    cloud_model: str = Field(default="gpt-4o-mini", min_length=1, max_length=120)
    repair_enabled: bool = True
    provider_name: str | None = Field(default=None, max_length=64)


class EvalTraceOut(BaseModel):
    id: UUID
    run_id: UUID
    test_case_id: UUID
    tier: Literal["local", "cloud"]
    verdict: VerdictType
    raw_output: str
    parsed_tool_call: dict[str, Any] | None = None
    repair_attempted: bool = False
    repair_succeeded: bool = False
    ttft_ms: int = 0
    total_latency_ms: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    category: str = "golden"
    complexity_score: float = 0.3
    is_multi_intent: bool = False
    user_input: str = ""
    expected_tool: str | None = None


class EvalRunOut(BaseModel):
    id: UUID
    project_id: UUID
    status: Literal["queued", "running", "completed", "failed"]
    local_model: str
    cloud_model: str
    repair_enabled: bool
    summary_metrics: dict[str, Any]
    created_at: str


class SimulateRequest(BaseModel):
    complexity_threshold: float = Field(default=0.6, ge=0.0, le=1.0)
    route_multi_intent_to_cloud: bool = True
    repair_enabled: bool = True


class ParetoPoint(BaseModel):
    complexity_threshold: float
    route_multi_intent_to_cloud: bool
    repair_enabled: bool
    accuracy_pct: float
    local_handle_pct: float
    p95_latency_ms: int
    cost_per_10k_usd: float
    wasted_retry_tokens: int
    is_pareto_optimal: bool = False


class SimulateResponse(BaseModel):
    run_id: UUID
    selected_point: ParetoPoint
    pareto_frontier: list[ParetoPoint]
    all_points: list[ParetoPoint]
    llm_calls_made: int = 0


class PolicyExportRequest(BaseModel):
    complexity_threshold: float = Field(default=0.6, ge=0.0, le=1.0)
    route_multi_intent_to_cloud: bool = True
    repair_enabled: bool = True
    local_model: str = Field(default="qwen2.5-1.5b-instruct-q4", max_length=120)
    cloud_model: str = Field(default="gpt-4o-mini", max_length=120)


class PolicyExportResponse(BaseModel):
    run_id: UUID
    sha256_checksum: str
    policy_json: dict[str, Any]
    python_snippet: str
    ts_snippet: str
