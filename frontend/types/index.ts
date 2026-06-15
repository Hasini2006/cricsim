// CricSim Frontend - TypeScript Type Definitions

export interface MatchState {
  target_runs: number;
  current_runs: number;
  balls_left: number;
  wickets_down: number;
  venue?: string;
  batting_team?: string;
}

export type DistributionLevel = "global" | "venue" | "team" | "venue+team";

export interface SimulationResult {
  win_probability: number;
  simulations: number;
  latency_ms: number;
  cache_hit: boolean;
  distribution_used: DistributionLevel;
  sample_size: number;
}

export interface DistributionSummary {
  version: string;
  generated_at: string;
  source: string;
  total_deliveries: number;
  available_venues: string[];
  available_teams: string[];
  global_sample_sizes: Record<string, number>;
}

export interface CacheStats {
  total_requests: number;
  cache_hits: number;
  cache_misses: number;
  hit_rate_percent: number;
  redis_connected: boolean;
}

export interface ApiError {
  error: string;
  detail: string | Array<{ field: string; message: string }>;
}

export interface MatchSummary {
  target: number;
  current: number;
  runsNeeded: number;
  ballsRemaining: number;
  wicketsInHand: number;
  requiredRunRate: number;
  currentRunRate: number;
}
