// CricSim Frontend - React Query Hooks

import { useMutation, useQuery } from "@tanstack/react-query";
import { runSimulation, fetchCacheStats, fetchHealth } from "@/services/api";
import type { MatchState, SimulationResult } from "@/types";

// ---------------------------------------------------------------------------
// Simulation mutation
// ---------------------------------------------------------------------------
export function useSimulation() {
  return useMutation<SimulationResult, Error, MatchState>({
    mutationFn: runSimulation,
    retry: false,
  });
}

// ---------------------------------------------------------------------------
// Cache stats query (refreshes every 10 seconds)
// ---------------------------------------------------------------------------
export function useCacheStats() {
  return useQuery({
    queryKey: ["cacheStats"],
    queryFn: fetchCacheStats,
    refetchInterval: 10_000,
    staleTime: 5_000,
  });
}

// ---------------------------------------------------------------------------
// Health query (refreshes every 30 seconds)
// ---------------------------------------------------------------------------
export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    refetchInterval: 30_000,
    staleTime: 15_000,
  });
}
