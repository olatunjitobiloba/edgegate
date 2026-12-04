"use client";

import { useQuery } from "@tanstack/react-query";
import { Check, Copy, Download, ShieldAlert, Sliders, Terminal, Zap } from "lucide-react";
import { useMemo, useState } from "react";
import { ParetoChart } from "@/components/pareto-chart";
import {
  EMBEDDED_RUNANYWHERE_PRESET,
  simulateSweepLocal,
  type EvalTrace,
  type RunAnywherePreset,
  type VerdictType,
} from "@/lib/edgegate-types";

const VERDICT_STYLES: Record<VerdictType, string> = {
  PASS: "bg-emerald-50 text-emerald-700 border-emerald-200",
  HALLUCINATED_SUCCESS: "bg-rose-50 text-rose-700 border-rose-200",
  WRONG_TOOL: "bg-red-50 text-red-700 border-red-200",
  SCHEMA_VIOLATION: "bg-amber-50 text-amber-700 border-amber-200",
  ARG_MISMATCH: "bg-amber-50 text-amber-700 border-amber-200",
  PROMPT_INJECTION_BREACH: "bg-red-50 text-red-800 border-red-300",
  TIMEOUT_ERROR: "bg-slate-100 text-slate-700 border-slate-300",
};

async function fetchRunAnywherePreset(): Promise<{ data: RunAnywherePreset; source: "live" | "embedded" }> {
  const baseUrl = process.env.NEXT_PUBLIC_BACKEND_URL?.trim();
  if (!baseUrl) {
    return { data: EMBEDDED_RUNANYWHERE_PRESET, source: "embedded" };
  }
  try {
    const res = await fetch(`${baseUrl.replace(/\/$/, "")}/v1/presets/runanywhere-rcli`, {
      cache: "no-store",
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const json = (await res.json()) as RunAnywherePreset;
    return { data: json, source: "live" };
  } catch {
    return { data: EMBEDDED_RUNANYWHERE_PRESET, source: "embedded" };
  }
}

export function EdgeGateStudio() {
  const [complexityThreshold, setComplexityThreshold] = useState(0.6);
  const [routeMultiIntentToCloud, setRouteMultiIntentToCloud] = useState(true);
  const [repairEnabled, setRepairEnabled] = useState(true);
  const [tierFilter, setTierFilter] = useState<"all" | "local" | "cloud">("all");
  const [verdictFilter, setVerdictFilter] = useState<string>("ALL");
  const [snippetTab, setSnippetTab] = useState<"python" | "ts" | "json">("python");
  const [copied, setCopied] = useState(false);

  const { data: presetWrap, isLoading } = useQuery({
    queryKey: ["runanywhere-preset"],
    queryFn: fetchRunAnywherePreset,
  });

  const preset = presetWrap?.data ?? EMBEDDED_RUNANYWHERE_PRESET;
  const source = presetWrap?.source ?? "embedded";

  // Zero-LLM deterministic sweep on every slider move
  const simulation = useMemo(
    () =>
      simulateSweepLocal(
        preset.run_id,
        preset.traces,
        complexityThreshold,
        routeMultiIntentToCloud,
        repairEnabled
      ),
    [preset.run_id, preset.traces, complexityThreshold, routeMultiIntentToCloud, repairEnabled]
  );

  const verdictCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const tr of preset.traces) {
      if (tr.tier === "local") {
        counts[tr.verdict] = (counts[tr.verdict] ?? 0) + 1;
      }
    }
    return counts;
  }, [preset.traces]);

  const filteredTraces = useMemo(() => {
    return preset.traces.filter((tr: EvalTrace) => {
      if (tierFilter !== "all" && tr.tier !== tierFilter) return false;
      if (verdictFilter !== "ALL" && tr.verdict !== verdictFilter) return false;
      return true;
    });
  }, [preset.traces, tierFilter, verdictFilter]);

  const exportedPython = `# EdgeGate Drop-In Hybrid Router
def select_tier(complexity_score: float, is_multi_intent: bool) -> str:
    if ${routeMultiIntentToCloud ? "True" : "False"} and is_multi_intent:
        return "${preset.cloud_model}"
    if complexity_score <= ${complexityThreshold.toFixed(2)}:
        return "${preset.local_model}"
    return "${preset.cloud_model}"`;

  const exportedTs = `// EdgeGate Drop-In Hybrid Router
export function selectTier(complexityScore: number, isMultiIntent: boolean): string {
  if (${routeMultiIntentToCloud} && isMultiIntent) {
    return "${preset.cloud_model}";
  }
  if (complexityScore <= ${complexityThreshold.toFixed(2)}) {
    return "${preset.local_model}";
  }
  return "${preset.cloud_model}";
}`;

  const exportedJson = JSON.stringify(
    {
      schema_version: "edgegate.policy.v1",
      run_id: preset.run_id,
      models: { local_candidate: preset.local_model, cloud_fallback: preset.cloud_model },
      thresholds: {
        complexity_threshold: Number(complexityThreshold.toFixed(2)),
        route_multi_intent_to_cloud: routeMultiIntentToCloud,
        repair_enabled: repairEnabled,
      },
      bounds: { max_repairs: 1, max_fallbacks: 1, local_timeout_s: 6, cloud_timeout_s: 15 },
      sha256_checksum: preset.policy_export.sha256_checksum,
    },
    null,
    2
  );

  const activeSnippet =
    snippetTab === "python" ? exportedPython : snippetTab === "ts" ? exportedTs : exportedJson;

  const handleCopy = async () => {
    await navigator.clipboard.writeText(activeSnippet);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleDownloadPolicy = () => {
    const blob = new Blob([exportedJson], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "edgegate-policy.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  if (isLoading) {
    return (
      <div className="space-y-4 animate-pulse" aria-label="Loading EdgeGate sandbox">
        <div className="h-24 rounded-xl bg-slate-200/70" />
        <div className="h-64 rounded-xl bg-slate-200/70" />
      </div>
    );
  }

  const sel = simulation.selected_point;

  return (
    <div className="space-y-6">
      {/* Top Status Strip */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between rounded-xl border border-slate-200 bg-white px-5 py-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700 border border-emerald-200">
              <Zap className="h-3 w-3" />
              30-Second RunAnywhere RCLI Sandbox
            </span>
            <span className="text-xs font-mono text-slate-500">
              {source === "live" ? "Live FastAPI Engine" : "Pre-computed Preset"}
            </span>
          </div>
          <p className="text-sm text-slate-600">
            Comparing <code className="font-mono text-xs bg-slate-100 px-1.5 py-0.5 rounded">{preset.local_model}</code>{" "}
            against <code className="font-mono text-xs bg-slate-100 px-1.5 py-0.5 rounded">{preset.cloud_model}</code>{" "}
            with <strong>0 LLM calls</strong> during Pareto simulation.
          </p>
        </div>
        <button
          onClick={handleDownloadPolicy}
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 transition cursor-pointer"
        >
          <Download className="h-4 w-4" />
          Export edgegate-policy.json
        </button>
      </div>

      {/* 4 High-Density KPI Metrics */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-medium text-slate-500">Simulated Accuracy</div>
          <div className="mt-1 text-2xl font-bold font-mono tabular-nums text-slate-900">
            {sel.accuracy_pct.toFixed(1)}%
          </div>
          <div className="mt-1 text-xs text-slate-500">Deterministic 7-verdict floor</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-medium text-slate-500">Local Handle Rate</div>
          <div className="mt-1 text-2xl font-bold font-mono tabular-nums text-emerald-700">
            {sel.local_handle_pct.toFixed(1)}%
          </div>
          <div className="mt-1 text-xs text-slate-500">Offloaded from cloud API</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-medium text-slate-500">p95 Latency</div>
          <div className="mt-1 text-2xl font-bold font-mono tabular-nums text-slate-900">
            {sel.p95_latency_ms} ms
          </div>
          <div className="mt-1 text-xs text-slate-500">Includes fallback penalties</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-medium text-slate-500">Cost / 10k Calls</div>
          <div className="mt-1 text-2xl font-bold font-mono tabular-nums text-slate-900">
            ${sel.cost_per_10k_usd.toFixed(2)}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            Wasted retry tokens: <span className="font-mono">{sel.wasted_retry_tokens}</span>
          </div>
        </div>
      </section>

      {/* Split Panel: Simulator Controls + Pareto Curve */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 rounded-xl border border-slate-200 bg-white p-5 space-y-5">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Sliders className="h-4 w-4 text-slate-600" />
            Routing Threshold Controls
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <label htmlFor="complexity-slider" className="font-medium text-slate-700">
                Max Local Complexity
              </label>
              <span className="font-mono text-xs font-semibold bg-slate-100 px-2 py-0.5 rounded">
                {complexityThreshold.toFixed(2)}
              </span>
            </div>
            <input
              id="complexity-slider"
              type="range"
              min={0.2}
              max={1.0}
              step={0.05}
              value={complexityThreshold}
              onChange={(e) => setComplexityThreshold(parseFloat(e.target.value))}
              className="w-full accent-slate-900 cursor-pointer"
            />
            <p className="text-xs text-slate-500">
              Requests above {complexityThreshold.toFixed(2)} route directly to {preset.cloud_model}.
            </p>
          </div>

          <label className="flex items-start gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={routeMultiIntentToCloud}
              onChange={(e) => setRouteMultiIntentToCloud(e.target.checked)}
              className="mt-1 h-4 w-4 accent-slate-900"
            />
            <div>
              <div className="text-sm font-medium text-slate-800">
                Route compound / multi-intent to cloud
              </div>
              <div className="text-xs text-slate-500">
                Prevents small-model HALLUCINATED_SUCCESS (&ldquo;Done!&rdquo; with 0 tool calls).
              </div>
            </div>
          </label>

          <label className="flex items-start gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={repairEnabled}
              onChange={(e) => setRepairEnabled(e.target.checked)}
              className="mt-1 h-4 w-4 accent-slate-900"
            />
            <div>
              <div className="text-sm font-medium text-slate-800">
                Enable 1-step Pydantic schema repair
              </div>
              <div className="text-xs text-slate-500">
                Max 1 bounded retry on SCHEMA_VIOLATION before cloud fallback.
              </div>
            </div>
          </label>
        </div>

        <div className="lg:col-span-7 rounded-xl border border-slate-200 bg-white p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">
              Pareto Cost vs. Accuracy Frontier
            </h2>
            <span className="text-xs font-mono text-slate-500">
              {simulation.pareto_frontier.length} optimal points
            </span>
          </div>
          <ParetoChart
            allPoints={simulation.all_points}
            frontier={simulation.pareto_frontier}
            selected={simulation.selected_point}
          />
        </div>
      </section>

      {/* Local Model 7-Verdict Breakdown */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-slate-600" />
            Small-Model Deterministic Verdict Breakdown ({preset.local_model})
          </h2>
          <button
            onClick={() => setVerdictFilter("ALL")}
            className="text-xs font-medium text-slate-600 hover:text-slate-900 cursor-pointer"
          >
            Reset filter
          </button>
        </div>
        <div className="flex flex-wrap gap-2">
          {Object.entries(verdictCounts).map(([verdict, count]) => (
            <button
              key={verdict}
              onClick={() => setVerdictFilter(verdict === verdictFilter ? "ALL" : verdict)}
              className={`inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-mono transition cursor-pointer ${
                VERDICT_STYLES[verdict as VerdictType] ?? "bg-slate-50 text-slate-700 border-slate-200"
              } ${verdictFilter === verdict ? "ring-2 ring-slate-900" : ""}`}
            >
              <span>{verdict}</span>
              <span className="font-bold">{count}</span>
            </button>
          ))}
        </div>
      </section>

      {/* Trace Inspector Table */}
      <section className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 px-5 py-4">
          <h2 className="text-sm font-semibold text-slate-900">
            Execution Trace Inspector ({filteredTraces.length})
          </h2>
          <div className="flex items-center gap-2">
            {(["all", "local", "cloud"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTierFilter(t)}
                className={`rounded-md px-2.5 py-1 text-xs font-medium capitalize transition cursor-pointer ${
                  tierFilter === t
                    ? "bg-slate-900 text-white"
                    : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                {t}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5 font-medium">Case</th>
                <th className="px-4 py-2.5 font-medium">Tier</th>
                <th className="px-4 py-2.5 font-medium">Verdict</th>
                <th className="px-4 py-2.5 font-medium">User Prompt & Raw Output</th>
                <th className="px-4 py-2.5 font-medium text-right">TTFT / Total</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredTraces.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                    No traces match the selected filters.
                  </td>
                </tr>
              ) : (
                filteredTraces.map((tr) => (
                  <tr key={tr.id} className="hover:bg-slate-50/70 align-top">
                    <td className="px-4 py-3 font-mono whitespace-nowrap text-slate-700">
                      <div>{tr.test_case_id}</div>
                      <div className="text-[11px] text-slate-400">{tr.category}</div>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-700">
                        {tr.tier}
                      </span>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <span
                        className={`inline-block rounded border px-2 py-0.5 font-mono text-[11px] ${
                          VERDICT_STYLES[tr.verdict]
                        }`}
                      >
                        {tr.verdict}
                      </span>
                      {tr.repair_attempted && (
                        <div className="mt-1 text-[10px] font-mono text-slate-500">
                          repair: {tr.repair_succeeded ? "fixed" : "failed"}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3 max-w-md space-y-1">
                      <div className="text-slate-900 font-medium">{tr.user_input}</div>
                      <div className="font-mono text-[11px] text-slate-500 break-all">
                        {tr.raw_output}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right font-mono whitespace-nowrap text-slate-600 tabular-nums">
                      <div>{tr.ttft_ms}ms ttft</div>
                      <div className="text-slate-400">{tr.total_latency_ms}ms total</div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Signed Policy & Drop-In SDK Snippet Exporter */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Terminal className="h-4 w-4 text-slate-600" />
            Drop-In Routing Policy & SDK Snippet
          </div>
          <div className="flex items-center gap-2">
            {(["python", "ts", "json"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setSnippetTab(tab)}
                className={`rounded-md px-2.5 py-1 text-xs font-mono uppercase transition cursor-pointer ${
                  snippetTab === tab
                    ? "bg-slate-900 text-white"
                    : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                {tab}
              </button>
            ))}
            <button
              onClick={handleCopy}
              className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
        </div>
        <pre className="overflow-x-auto rounded-lg bg-slate-950 p-4 text-xs font-mono text-slate-100 leading-relaxed">
          <code>{activeSnippet}</code>
        </pre>
      </section>
    </div>
  );
}
