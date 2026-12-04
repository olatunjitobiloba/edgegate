import Link from "next/link";
import { EdgeGateStudio } from "@/components/edgegate-studio";

export default function DashboardPage() {
  return (
    <main className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              href="/"
              className="h-7 w-7 rounded-lg bg-slate-900 text-white flex items-center justify-center font-mono text-xs font-bold"
            >
              EG
            </Link>
            <div>
              <h1 className="text-base font-semibold tracking-tight text-slate-900">
                EdgeGate Eval &amp; Routing Studio
              </h1>
              <p className="text-xs text-slate-500">
                Deterministic 7-Verdict Grader · Zero-LLM Pareto Simulator · Signed Policy Export
              </p>
            </div>
          </div>
          <Link
            href="/"
            className="inline-flex items-center justify-center rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 transition"
          >
            Back to Overview
          </Link>
        </div>
      </header>

      <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
        <EdgeGateStudio />
      </div>
    </main>
  );
}
