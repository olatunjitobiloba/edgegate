"""Zero-LLM Pareto Routing Simulator over stored evaluation traces."""

from __future__ import annotations

import math
from typing import Any
from uuid import UUID

from app.schemas import ParetoPoint, SimulateRequest, SimulateResponse

THRESHOLDS = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]


def _p95(values: list[int]) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return int(ordered[idx])


def _evaluate_policy(
    paired_cases: list[dict[str, Any]],
    complexity_threshold: float,
    route_multi_intent_to_cloud: bool,
    repair_enabled: bool,
) -> ParetoPoint:
    total_cases = len(paired_cases)
    if total_cases == 0:
        return ParetoPoint(
            complexity_threshold=complexity_threshold,
            route_multi_intent_to_cloud=route_multi_intent_to_cloud,
            repair_enabled=repair_enabled,
            accuracy_pct=0.0,
            local_handle_pct=0.0,
            p95_latency_ms=0,
            cost_per_10k_usd=0.0,
            wasted_retry_tokens=0,
        )

    passed = 0
    local_handled = 0
    latencies: list[int] = []
    total_cost_usd = 0.0
    wasted_tokens = 0

    for item in paired_cases:
        local_trace = item.get("local")
        cloud_trace = item.get("cloud")
        complexity = float(item.get("complexity_score", 0.3))
        is_multi = bool(item.get("is_multi_intent", False))

        route_local = complexity <= complexity_threshold and not (route_multi_intent_to_cloud and is_multi)

        if route_local and local_trace is not None:
            local_verdict = local_trace["verdict"]
            local_cost = float(local_trace.get("cost_usd", 0.0))
            local_lat = int(local_trace.get("total_latency_ms", 0))
            local_tokens = int(local_trace.get("prompt_tokens", 0)) + int(local_trace.get("completion_tokens", 0))

            # If repair is disabled, a trace that only passed via repair counts as SCHEMA_VIOLATION
            if not repair_enabled and local_trace.get("repair_attempted") and local_trace.get("repair_succeeded"):
                local_verdict = "SCHEMA_VIOLATION"

            if local_verdict == "PASS":
                passed += 1
                local_handled += 1
                latencies.append(local_lat)
                total_cost_usd += local_cost
            else:
                # Failed local attempt wastes tokens & falls back to cloud (max_fallbacks=1)
                wasted_tokens += local_tokens
                if cloud_trace is not None:
                    latencies.append(local_lat + int(cloud_trace.get("total_latency_ms", 0)))
                    total_cost_usd += local_cost + float(cloud_trace.get("cost_usd", 0.0))
                    if cloud_trace["verdict"] == "PASS":
                        passed += 1
                else:
                    latencies.append(local_lat)
                    total_cost_usd += local_cost
        elif cloud_trace is not None:
            latencies.append(int(cloud_trace.get("total_latency_ms", 0)))
            total_cost_usd += float(cloud_trace.get("cost_usd", 0.0))
            if cloud_trace["verdict"] == "PASS":
                passed += 1

    accuracy_pct = round((passed / total_cases) * 100.0, 2)
    local_handle_pct = round((local_handled / total_cases) * 100.0, 2)
    p95_lat = _p95(latencies)
    successful_calls = max(1, passed)
    cost_per_10k = round((total_cost_usd / successful_calls) * 10_000.0, 4)

    return ParetoPoint(
        complexity_threshold=complexity_threshold,
        route_multi_intent_to_cloud=route_multi_intent_to_cloud,
        repair_enabled=repair_enabled,
        accuracy_pct=accuracy_pct,
        local_handle_pct=local_handle_pct,
        p95_latency_ms=p95_lat,
        cost_per_10k_usd=cost_per_10k,
        wasted_retry_tokens=wasted_tokens,
    )


def _mark_pareto_frontier(points: list[ParetoPoint]) -> list[ParetoPoint]:
    """Mark points that are not strictly dominated on (higher accuracy, lower cost_per_10k_usd)."""
    frontier: list[ParetoPoint] = []
    for candidate in points:
        dominated = any(
            (
                other.accuracy_pct >= candidate.accuracy_pct
                and other.cost_per_10k_usd <= candidate.cost_per_10k_usd
                and (
                    other.accuracy_pct > candidate.accuracy_pct
                    or other.cost_per_10k_usd < candidate.cost_per_10k_usd
                )
            )
            for other in points
        )
        candidate.is_pareto_optimal = not dominated
        if candidate.is_pareto_optimal:
            frontier.append(candidate)
    frontier.sort(key=lambda p: (p.cost_per_10k_usd, -p.accuracy_pct))
    return frontier


def simulate_routing(
    run_id: UUID,
    traces: list[dict[str, Any]],
    request: SimulateRequest,
) -> SimulateResponse:
    """Group traces by test_case_id and run a deterministic zero-LLM Pareto sweep."""
    by_case: dict[str, dict[str, Any]] = {}
    for tr in traces:
        cid = str(tr["test_case_id"])
        entry = by_case.setdefault(
            cid,
            {
                "complexity_score": tr.get("complexity_score", 0.3),
                "is_multi_intent": tr.get("is_multi_intent", False),
                "local": None,
                "cloud": None,
            },
        )
        entry[tr["tier"]] = tr

    paired_cases = list(by_case.values())
    all_points: list[ParetoPoint] = []

    for thresh in THRESHOLDS:
        for multi_cloud in (True, False):
            pt = _evaluate_policy(
                paired_cases,
                complexity_threshold=thresh,
                route_multi_intent_to_cloud=multi_cloud,
                repair_enabled=request.repair_enabled,
            )
            all_points.append(pt)

    frontier = _mark_pareto_frontier(all_points)
    selected = _evaluate_policy(
        paired_cases,
        complexity_threshold=request.complexity_threshold,
        route_multi_intent_to_cloud=request.route_multi_intent_to_cloud,
        repair_enabled=request.repair_enabled,
    )
    selected.is_pareto_optimal = any(
        f.accuracy_pct == selected.accuracy_pct and f.cost_per_10k_usd == selected.cost_per_10k_usd
        for f in frontier
    )

    return SimulateResponse(
        run_id=run_id,
        selected_point=selected,
        pareto_frontier=frontier,
        all_points=all_points,
        llm_calls_made=0,
    )
