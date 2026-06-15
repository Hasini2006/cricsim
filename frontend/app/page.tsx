// CricSim Frontend - Dashboard Page

"use client";

import { useState } from "react";
import { MatchInputForm } from "@/components/MatchInputForm";
import { ResultsCard } from "@/components/ResultsCard";
import { CacheStatsPanel } from "@/components/CacheStatsPanel";
import { useSimulation } from "@/hooks/useSimulation";
import { useDistributions } from "@/hooks/useDistributions";
import type { MatchState } from "@/types";

export default function DashboardPage() {
  const { mutate, data: result, isPending, isError, error, reset } = useSimulation();
  const { data: distData } = useDistributions();
  const [lastState, setLastState] = useState<MatchState | null>(null);

  function handleSubmit(state: MatchState) {
    setLastState(state);
    reset();
    mutate(state);
  }

  return (
    <div className="space-y-8">
      {/* Hero */}
      <section className="text-center space-y-3 pb-4">
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 text-xs font-medium mb-2">
          <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
          Powered by 10,000 Monte Carlo Simulations
        </div>
        <h1 className="text-3xl sm:text-5xl font-black text-white tracking-tight leading-tight">
          IPL Win{" "}
          <span className="bg-gradient-to-r from-cyan-400 to-violet-500 bg-clip-text text-transparent">
            Probability
          </span>{" "}
          Engine
        </h1>
        <p className="text-slate-400 max-w-xl mx-auto text-sm sm:text-base">
          Enter the match state below. The engine runs 10,000 simulated innings
          using real IPL ball-by-ball probability distributions and returns a
          precise win probability in milliseconds.
        </p>
      </section>

      {/* Main grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input card */}
        <div className="card space-y-5">
          <div>
            <h2 className="text-lg font-bold text-white">Match State</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Enter the current match situation for the batting team
            </p>
          </div>
          <MatchInputForm 
            onSubmit={handleSubmit} 
            isLoading={isPending} 
            availableVenues={distData?.available_venues}
            availableTeams={distData?.available_teams}
          />
        </div>

        {/* Results / placeholder */}
        <div>
          {isPending && (
            <div className="card h-full flex flex-col items-center justify-center gap-4 min-h-[320px] animate-pulse">
              <div className="w-16 h-16 rounded-full bg-cyan-500/20 flex items-center justify-center">
                <svg
                  className="animate-spin h-8 w-8 text-cyan-400"
                  viewBox="0 0 24 24"
                  fill="none"
                >
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                  />
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8v8H4z"
                  />
                </svg>
              </div>
              <div className="text-center">
                <p className="text-white font-semibold">Running simulations…</p>
                <p className="text-sm text-slate-400 mt-1">10,000 innings being simulated</p>
              </div>
            </div>
          )}

          {isError && (
            <div className="card border-red-500/30 bg-red-500/5 flex flex-col gap-3 min-h-[200px] justify-center items-center text-center">
              <div className="text-3xl">⚠️</div>
              <div>
                <p className="text-red-400 font-semibold">Simulation Failed</p>
                <p className="text-sm text-slate-400 mt-1">
                  {error?.message ?? "An unexpected error occurred."}
                </p>
              </div>
              <button
                onClick={() => reset()}
                className="text-xs text-slate-400 underline underline-offset-2 hover:text-white transition-colors"
              >
                Dismiss
              </button>
            </div>
          )}

          {result && lastState && !isPending && (
            <ResultsCard result={result} matchState={lastState} />
          )}

          {!isPending && !isError && !result && (
            <div className="card border-dashed border-white/10 flex flex-col items-center justify-center gap-3 min-h-[320px] text-center">
              <div className="text-4xl opacity-30">🏏</div>
              <p className="text-slate-500 text-sm">
                Fill in the match state and click{" "}
                <span className="text-slate-400">Run Simulation</span> to see results
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Cache stats */}
      <CacheStatsPanel />
    </div>
  );
}
