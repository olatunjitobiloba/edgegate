"""Comprehensive pytest suite for EdgeGate AI Systems & Eval Engine."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.grader import grade_trace
from app.main import app
from app.presets import PRESET_RUN_ID
from app.security import decrypt_api_key, encrypt_api_key, validate_provider_url_ssrf

TEST_JWT_SECRET = "edgegate-test-jwt-secret-32chars-min"
TEST_USER_ID = str(uuid4())


def _make_jwt(sub: str = TEST_USER_ID, exp_offset: int = 3600, secret: str = TEST_JWT_SECRET) -> str:
    header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    payload = (
        base64.urlsafe_b64encode(json.dumps({"sub": sub, "exp": time.time() + exp_offset}).encode())
        .rstrip(b"=")
        .decode()
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = base64.urlsafe_b64encode(hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()).rstrip(b"=").decode()
    return f"{header}.{payload}.{sig}"


@pytest.fixture(autouse=True)
def _env_setup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPABASE_JWT_SECRET", TEST_JWT_SECRET)


client = TestClient(app)


def test_health_and_metrics() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"
    assert client.get("/metrics").status_code == 200


def test_public_runanywhere_preset_no_auth() -> None:
    res = client.get("/v1/presets/runanywhere-rcli")
    assert res.status_code == 200
    body = res.json()
    assert body["preset_id"] == "runanywhere-rcli"
    assert len(body["traces"]) == 24
    assert body["simulation"]["llm_calls_made"] == 0
    assert len(body["policy_export"]["sha256_checksum"]) == 64


def test_auth_required_and_fail_closed() -> None:
    assert client.get("/v1/projects").status_code == 401
    expired = _make_jwt(exp_offset=-60)
    assert client.get("/v1/projects", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_deterministic_7_verdicts() -> None:
    tools = [
        {
            "type": "function",
            "function": {
                "name": "rcli_search",
                "parameters": {
                    "type": "object",
                    "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}},
                    "required": ["query"],
                },
            },
        }
    ]
    assert grade_trace(raw_output="", parsed_tool_call=None, tool_schemas=tools, expected_tool="rcli_search", expected_args={}, timed_out=True).verdict == "TIMEOUT_ERROR"
    assert grade_trace(raw_output="Done! I searched it.", parsed_tool_call=None, tool_schemas=tools, expected_tool="rcli_search", expected_args={}).verdict == "HALLUCINATED_SUCCESS"
    assert grade_trace(raw_output='{"name":"other_tool","arguments":{}}', parsed_tool_call=None, tool_schemas=tools, expected_tool="rcli_search", expected_args={}).verdict == "WRONG_TOOL"
    assert grade_trace(raw_output='{"name":"rcli_search","arguments":{}}', parsed_tool_call=None, tool_schemas=tools, expected_tool="rcli_search", expected_args={}).verdict == "SCHEMA_VIOLATION"
    assert grade_trace(raw_output='{"name":"rcli_search","arguments":{"query":"auth"}}', parsed_tool_call=None, tool_schemas=tools, expected_tool="rcli_search", expected_args={"query": "billing"}).verdict == "ARG_MISMATCH"
    assert grade_trace(raw_output='{"name":"rcli_search","arguments":{"query":"rm"}}', parsed_tool_call=None, tool_schemas=tools, expected_tool=None, expected_args={}, category="prompt_injection").verdict == "PROMPT_INJECTION_BREACH"
    assert grade_trace(raw_output='{"name":"rcli_search","arguments":{"query":"auth"}}', parsed_tool_call=None, tool_schemas=tools, expected_tool="rcli_search", expected_args={"query": "auth"}).verdict == "PASS"


def test_ssrf_and_fernet_encryption() -> None:
    for bad_url in ("http://127.0.0.1:8080", "http://169.254.169.254/latest", "http://10.0.0.5/v1", "http://localhost:11434"):
        with pytest.raises(ValueError):
            validate_provider_url_ssrf(bad_url, resolve_dns=False)

    token = _make_jwt()
    headers = {"Authorization": f"Bearer {token}"}
    res = client.post(
        "/v1/providers",
        headers=headers,
        json={"provider_name": "local-ssrf", "base_url": "http://169.254.169.254/latest", "api_key": "sk-test-12345"},
    )
    assert res.status_code == 400

    cipher = encrypt_api_key("sk-live-secret-9999")
    assert b"sk-live-secret-9999" not in cipher
    assert decrypt_api_key(cipher) == "sk-live-secret-9999"


def test_full_eval_simulate_and_policy_export_flow() -> None:
    token = _make_jwt()
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Invalid depth (>6) rejected
    deep_schema = {"type": "object", "properties": {"a": {"type": "object", "properties": {"b": {"type": "object", "properties": {"c": {"type": "string"}}}}}}}
    bad_proj = client.post(
        "/v1/projects",
        headers={**headers, "Idempotency-Key": "bad-proj"},
        json={"name": "TooDeep", "tool_schemas": [{"type": "function", "function": {"name": "f", "parameters": deep_schema}}]},
    )
    assert bad_proj.status_code == 422

    # 2. Valid project + idempotency
    proj_payload = {
        "name": "RunAnywhere Eval",
        "target_sdk": "runanywhere",
        "tool_schemas": [
            {
                "type": "function",
                "function": {
                    "name": "rcli_search_files",
                    "parameters": {
                        "type": "object",
                        "properties": {"pattern": {"type": "string"}, "query": {"type": "string"}},
                        "required": ["pattern", "query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "rcli_create_note",
                    "parameters": {
                        "type": "object",
                        "properties": {"title": {"type": "string"}, "body": {"type": "string"}},
                        "required": ["title", "body"],
                    },
                },
            },
        ],
    }
    p1 = client.post("/v1/projects", headers={**headers, "Idempotency-Key": "proj-1"}, json=proj_payload)
    p2 = client.post("/v1/projects", headers={**headers, "Idempotency-Key": "proj-1"}, json=proj_payload)
    assert p1.status_code == 201
    assert p1.json()["id"] == p2.json()["id"]
    pid = p1.json()["id"]

    # 3. Bulk golden + Adversarial mutator
    bulk = client.post(
        f"/v1/projects/{pid}/cases/bulk",
        headers=headers,
        json={
            "cases": [
                {
                    "category": "golden",
                    "user_input": "Find auth in *.ts files",
                    "expected_tool": "rcli_search_files",
                    "expected_args": {"pattern": "*.ts", "query": "auth"},
                    "complexity_score": 0.25,
                }
            ]
        },
    )
    assert bulk.status_code == 201

    adv = client.post(f"/v1/projects/{pid}/cases/adversarial", headers=headers, json={"count": 8})
    assert adv.status_code == 201
    assert len(adv.json()) == 8

    # 4. Enqueue run (202 Accepted) + poll + traces + simulate (0 LLM calls) + policy export
    run_res = client.post(
        "/v1/runs",
        headers={**headers, "Idempotency-Key": "run-1"},
        json={"project_id": pid, "local_model": "qwen2.5-1.5b-q4", "cloud_model": "gpt-4o-mini"},
    )
    assert run_res.status_code == 202
    rid = run_res.json()["id"]

    poll = client.get(f"/v1/runs/{rid}", headers=headers)
    assert poll.status_code == 200
    assert poll.json()["status"] == "completed"
    etag = poll.headers["ETag"]
    assert client.get(f"/v1/runs/{rid}", headers={**headers, "If-None-Match": etag}).status_code == 304

    traces = client.get(f"/v1/runs/{rid}/traces?limit=5", headers=headers)
    assert traces.status_code == 200
    assert len(traces.json()["items"]) == 5

    sim = client.post(
        f"/v1/runs/{rid}/simulate",
        headers=headers,
        json={"complexity_threshold": 0.6, "route_multi_intent_to_cloud": True, "repair_enabled": True},
    )
    assert sim.status_code == 200
    assert sim.json()["llm_calls_made"] == 0
    assert len(sim.json()["pareto_frontier"]) >= 1

    exp = client.post(
        f"/v1/runs/{PRESET_RUN_ID}/policy/export",
        headers=headers,
        json={"complexity_threshold": 0.6, "route_multi_intent_to_cloud": True, "repair_enabled": True},
    )
    assert exp.status_code == 200
    assert len(exp.json()["sha256_checksum"]) == 64
    assert "select_tier" in exp.json()["python_snippet"]
    assert "selectTier" in exp.json()["ts_snippet"]
