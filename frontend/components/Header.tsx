// CricSim Frontend - Header Component

"use client";

import { useHealth } from "@/hooks/useSimulation";

export function Header() {
  const { data: health } = useHealth();

  return (
    <header className="sticky top-0 z-50 glass border-b border-white/10">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex items-center justify-between">
        {/* Logo */}
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cyan-400 to-violet-600 flex items-center justify-center text-sm font-black text-white shadow-lg">
            🏏
          </div>
          <div>
            <h1 className="text-base font-black text-white tracking-tight">CricSim</h1>
            <p className="text-[10px] text-slate-400 leading-none">IPL Win Probability Engine</p>
          </div>
        </div>

        {/* Status indicator */}
        <div className="flex items-center gap-2">
          <div
            className={`w-2 h-2 rounded-full ${
              health?.status === "healthy"
                ? "bg-emerald-400 animate-pulse"
                : "bg-red-400"
            }`}
          />
          <span className="text-xs text-slate-400 hidden sm:block">
            {health?.status === "healthy" ? "API Online" : "API Offline"}
          </span>
          <span
            className={`text-xs px-2 py-0.5 rounded-full hidden sm:block ${
              health?.redis === "connected"
                ? "bg-cyan-500/20 text-cyan-400"
                : "bg-slate-600/30 text-slate-400"
            }`}
          >
            Redis {health?.redis ?? "—"}
          </span>
        </div>
      </div>
    </header>
  );
}
