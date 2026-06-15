// CricSim Frontend - Match Summary Panel

"use client";

import type { MatchState } from "@/types";

interface Props {
  matchState: MatchState;
}

function Row({ label, value, highlight }: { label: string; value: string | number; highlight?: boolean }) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-white/5 last:border-0">
      <span className="text-sm text-slate-400">{label}</span>
      <span className={`text-sm font-semibold tabular-nums ${highlight ? "text-cyan-400" : "text-white"}`}>
        {value}
      </span>
    </div>
  );
}

export function MatchSummaryPanel({ matchState }: Props) {
  const { target_runs, current_runs, balls_left, wickets_down } = matchState;
  const runsNeeded = target_runs - current_runs;
  const wicketsInHand = 10 - wickets_down;
  const oversCompleted = (120 - balls_left) / 6;
  const currentRunRate =
    oversCompleted > 0 ? (current_runs / oversCompleted).toFixed(2) : "—";
  const requiredRunRate =
    balls_left > 0 ? ((runsNeeded * 6) / balls_left).toFixed(2) : "∞";

  return (
    <div className="bg-white/5 rounded-xl p-4 border border-white/10">
      <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-3">
        Match Summary
      </h3>
      <Row label="Target" value={target_runs} />
      <Row label="Current Score" value={current_runs} />
      <Row label="Runs Needed" value={runsNeeded} highlight />
      <Row label="Balls Remaining" value={balls_left} />
      <Row label="Wickets in Hand" value={wicketsInHand} />
      <Row label="Current Run Rate" value={currentRunRate} />
      <Row label="Required Run Rate" value={requiredRunRate} highlight />
    </div>
  );
}
