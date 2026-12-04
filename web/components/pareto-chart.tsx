"use client";

import type { ParetoPoint } from "@/lib/edgegate-types";

interface ParetoChartProps {
  allPoints: ParetoPoint[];
  frontier: ParetoPoint[];
  selected: ParetoPoint;
}

export function ParetoChart({ allPoints, frontier, selected }: ParetoChartProps) {
  const width = 560;
  const height = 240;
  const padL = 48;
  const padR = 20;
  const padT = 20;
  const padB = 38;

  const maxCost = Math.max(
    1,
    ...allPoints.map((p) => p.cost_per_10k_usd),
    selected.cost_per_10k_usd
  );
  const minAcc = Math.max(0, Math.min(60, ...allPoints.map((p) => p.accuracy_pct)) - 5);
  const maxAcc = 100;

  const toX = (cost: number) =>
    padL + (cost / maxCost) * (width - padL - padR);
  const toY = (acc: number) =>
    height - padB - ((acc - minAcc) / Math.max(1, maxAcc - minAcc)) * (height - padT - padB);

  const frontierPath = frontier
    .map((pt, i) => `${i === 0 ? "M" : "L"} ${toX(pt.cost_per_10k_usd).toFixed(1)} ${toY(pt.accuracy_pct).toFixed(1)}`)
    .join(" ");

  return (
    <div className="w-full overflow-x-auto">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full min-w-[320px] h-auto select-none"
        role="img"
        aria-label="Pareto routing curve plotting cost per 10k calls against accuracy"
      >
        {/* Grid lines */}
        {[minAcc, (minAcc + 100) / 2, 100].map((tick) => {
          const y = toY(tick);
          return (
            <g key={tick}>
              <line
                x1={padL}
                y1={y}
                x2={width - padR}
                y2={y}
                stroke="#e2e8f0"
                strokeDasharray="3 3"
              />
              <text
                x={padL - 8}
                y={y + 4}
                textAnchor="end"
                className="fill-slate-500 text-[10px] font-mono"
              >
                {tick.toFixed(0)}%
              </text>
            </g>
          );
        })}

        {/* Axis labels */}
        <text
          x={(padL + width - padR) / 2}
          y={height - 6}
          textAnchor="middle"
          className="fill-slate-500 text-[10px] font-medium"
        >
          USD Cost / 10k Successful Calls (max ${maxCost.toFixed(2)})
        </text>

        {/* Pareto frontier line */}
        {frontierPath && (
          <path
            d={frontierPath}
            fill="none"
            stroke="#0f172a"
            strokeWidth={2}
          />
        )}

        {/* All swept points */}
        {allPoints.map((pt, idx) => (
          <circle
            key={`${pt.complexity_threshold}-${pt.route_multi_intent_to_cloud}-${idx}`}
            cx={toX(pt.cost_per_10k_usd)}
            cy={toY(pt.accuracy_pct)}
            r={pt.is_pareto_optimal ? 4.5 : 3}
            className={
              pt.is_pareto_optimal
                ? "fill-slate-900 stroke-white stroke-[1.5]"
                : "fill-slate-300"
            }
          />
        ))}

        {/* Selected active threshold point */}
        <circle
          cx={toX(selected.cost_per_10k_usd)}
          cy={toY(selected.accuracy_pct)}
          r={7}
          className="fill-emerald-600/20 stroke-emerald-600 stroke-2"
        />
        <circle
          cx={toX(selected.cost_per_10k_usd)}
          cy={toY(selected.accuracy_pct)}
          r={3.5}
          className="fill-emerald-600"
        />
      </svg>
    </div>
  );
}
