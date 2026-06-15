// CricSim Frontend - Axios API Service

import axios, { AxiosError } from "axios";
import type { MatchState, SimulationResult, CacheStats, ApiError, DistributionSummary } from "@/types";

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1",
  timeout: 30_000,
  headers: {
    "Content-Type": "application/json",
  },
});

// ---------------------------------------------------------------------------
// Response interceptor — normalise error shape
// ---------------------------------------------------------------------------
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiError>) => {
    const message =
      error.response?.data?.detail
        ? typeof error.response.data.detail === "string"
          ? error.response.data.detail
          : error.response.data.detail.map((e) => e.message).join("; ")
        : error.message;
    return Promise.reject(new Error(message));
  }
);

// ---------------------------------------------------------------------------
// API calls
// ---------------------------------------------------------------------------

export async function runSimulation(state: MatchState): Promise<SimulationResult> {
  const { data } = await api.post<SimulationResult>("/simulate", state);
  return data;
}

export async function fetchCacheStats(): Promise<CacheStats> {
  const { data } = await api.get<CacheStats>("/cache/stats");
  return data;
}

export async function fetchHealth(): Promise<{ status: string; redis: string; distributions_loaded?: boolean; distribution_version?: string }> {
  const { data } = await api.get("/health");
  return data;
}

export async function fetchDistributions(): Promise<DistributionSummary> {
  const { data } = await api.get<DistributionSummary>("/distributions");
  return data;
}
