import Link from "next/link";
import { ArrowRight, CheckCircle2, ShieldCheck, Sliders, Terminal } from "lucide-react";

const VERDICTS = [
  "PASS",
  "HALLUCINATED_SUCCESS",
  "WRONG_TOOL",
  "SCHEMA_VIOLATION",
  "ARG_MISMATCH",
  "PROMPT_INJECTION_BREACH",
  "TIMEOUT_ERROR",
];

export default function HomePage() {
  return (
    <main className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="h-7 w-7 rounded-lg bg-slate-900 text-white flex items-center justify-center font-mono text-xs font-bold">
              EG
            </div>
            <span className="font-semibold tracking-tight text-slate-900">EdgeGate</span>
          </div>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800 transition"
          >
            Open Sandbox
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
        <div className="max-w-3xl space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-700">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            Hybrid AI Routing Simulator & Small-Model Tool-Calling Eval Harness
          </div>
          <h1 className="text-3xl sm:text-5xl font-bold tracking-tight text-slate-950 leading-[1.1]">
            Stop silent tool-call hallucinations before production.
          </h1>
          <p className="text-base sm:text-lg text-slate-600 max-w-2xl leading-relaxed">
            Small quantized models (0.5B–4B) save 60–80% on inference—until they reply{" "}
            <code className="font-mono text-sm bg-rose-50 text-rose-700 px-1.5 py-0.5 rounded border border-rose-200">
              &ldquo;Done!&rdquo;
            </code>{" "}
            with zero tool calls on compound commands. EdgeGate stress-tests your exact JSON tool
            contracts and compiles a signed hybrid routing policy.
          </p>
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-5 py-3 text-sm font-medium text-white hover:bg-slate-800 transition"
            >
              Launch 30-Second RunAnywhere Sandbox
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>

        {/* 7-Verdict Deterministic Taxonomy */}
        <div className="mt-12 rounded-xl border border-slate-200 bg-white p-5">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            7-Verdict Deterministic Grading Taxonomy (0% Judge Drift)
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            {VERDICTS.map((v) => (
              <span
                key={v}
                className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 font-mono text-xs text-slate-700"
              >
                {v}
              </span>
            ))}
          </div>
        </div>

        {/* 3 Core Pillars */}
        <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-2">
            <ShieldCheck className="h-5 w-5 text-slate-800" />
            <h2 className="text-sm font-semibold text-slate-900">
              Adversarial Mutator & 1-Step Repair
            </h2>
            <p className="text-xs text-slate-600 leading-relaxed">
              Generates compound, missing-argument, ambiguous, and prompt-injection traps from your
              JSON Schema Draft-07 contracts with bounded 1-step Pydantic repair.
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-2">
            <Sliders className="h-5 w-5 text-slate-800" />
            <h2 className="text-sm font-semibold text-slate-900">
              Zero-LLM Pareto Routing Simulator
            </h2>
            <p className="text-xs text-slate-600 leading-relaxed">
              Sweep complexity and multi-intent thresholds over stored traces with 0 LLM calls,
              accounting for wasted tokens on failed local retries.
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-2">
            <Terminal className="h-5 w-5 text-slate-800" />
            <h2 className="text-sm font-semibold text-slate-900">
              SHA-256 Signed Policy & SDK Export
            </h2>
            <p className="text-xs text-slate-600 leading-relaxed">
              Export <code className="font-mono">edgegate-policy.json</code> with canonical SHA-256
              checksums plus drop-in Python and TypeScript router snippets.
            </p>
          </div>
        </div>

        <div className="mt-8 flex items-center gap-2 text-xs text-slate-500">
          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          Pre-loaded with RunAnywhere RCLI starter tools · Ready in under 30 seconds
        </div>
      </section>
    </main>
  );
}
