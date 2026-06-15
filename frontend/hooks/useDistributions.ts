import { useQuery } from "@tanstack/react-query";
import { fetchDistributions } from "@/services/api";
import type { DistributionSummary, ApiError } from "@/types";

export function useDistributions() {
  return useQuery<DistributionSummary, ApiError>({
    queryKey: ["distributions"],
    queryFn: fetchDistributions,
    staleTime: 60 * 60 * 1000, // 1 hour
    retry: 2,
  });
}
