// CricSim Frontend - Cache Stats Panel

"use client";

import { useCacheStats } from "@/hooks/useSimulation";

export function CacheStatsPanel() {
  const { data: stats, isLoading } = useCacheStats();

  if (isLoading || !stats) {
    return (
      <div className="card animate-pulse">
        <div className="h-4 bg-white/10 rounded w-32 mb-4" />
        <div className="grid grid-cols-2 gap-3">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-12 bg-white/5 rounded-xl" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-bold text-white uppercase tracking-wider">Cache Statistics</h3>
        <div
          className={`flex items-center gap-1.5 text-xs ${
            stats.redis_connected ? "text-emerald-400" : "text-slate-500"
          }`}
        >
          <div
            className={`w-1.5 h-1.5 rounded-full ${
              stats.redis_connected ? "bg-emerald-400" : "bg-slate-500"
            }`}
          />
          {stats.redis_connected ? "Redis Connected" : "Redis Offline"}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3">
        {[
          { label: "Total Requests", value: stats.total_requests.toLocaleString() },
          { label: "Cache Hits", value: stats.cache_hits.toLocaleString() },
          { label: "Cache Misses", value: stats.cache_misses.toLocaleString() },
          {
            label: "Hit Rate",
            value: `${stats.hit_rate_percent.toFixed(1)}%`,
          },
        ].map(({ label, value }) => (
          <div
            key={label}
            className="flex flex-col gap-0.5 p-3 rounded-xl bg-white/5 border border-white/10"
          >
            <span className="text-base font-bold text-cyan-400 tabular-nums">{value}</span>
            <span className="text-[11px] text-slate-400">{label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
