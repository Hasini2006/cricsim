// CricSim Frontend - Simulation Results Card

"use client";

import type { SimulationResult, MatchState } from "@/types";
import { ProbabilityGauge } from "./ProbabilityGauge";
import { MatchSummaryPanel } from "./MatchSummaryPanel";

interface Props {
  result: SimulationResult;
  matchState: MatchState;
}

function StatBadge({
  label,
  value,
  accent,
}: {
  label: string;
  value: string | number;
  accent?: boolean;
}) {
  return (
    <div className="flex flex-col items-center gap-1 p-3 rounded-xl bg-white/5 border border-white/10">
      <span className={`text-lg font-bold tabular-nums ${accent ? "text-cyan-400" : "text-white"}`}>
        {value}
      </span>
      <span className="text-[11px] text-slate-400 uppercase tracking-wide">{label}</span>
    </div>
  );
}

export function ResultsCard({ result, matchState }: Props) {
  return (
    <div className="card animate-fade-in space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-white">Simulation Results</h2>
        <span
          className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${
            result.cache_hit
              ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
              : "bg-violet-500/20 text-violet-400 border border-violet-500/30"
          }`}
        >
          {result.cache_hit ? "⚡ Cache Hit" : "🎲 Simulated"}
        </span>
      </div>

      {/* Gauge */}
      <div className="flex justify-center">
        <ProbabilityGauge probability={result.win_probability} />
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 gap-3">
        <StatBadge label="Simulations" value={result.simulations.toLocaleString()} />
        <StatBadge label="Latency" value={`${result.latency_ms.toFixed(1)}ms`} accent />
        <StatBadge label="Model Depth" value={result.distribution_used.toUpperCase()} />
        <StatBadge label="Real Balls Used" value={result.sample_size.toLocaleString()} />
      </div>

      {/* Match summary */}
      <MatchSummaryPanel matchState={matchState} />
    </div>
  );
}
