"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { MEVFeed } from "@/components/MEVFeed";
import { StatsCards } from "@/components/StatsCards";

export default function HomePage() {
  const { data: events, isLoading: eventsLoading } = useQuery({
    queryKey: ["events"],
    queryFn: () => api.events({ limit: 20 }),
    refetchInterval: 5_000,
  });

  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ["stats"],
    queryFn: api.stats,
    refetchInterval: 5_000,
  });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-white">Live MEV Feed</h1>
        <p className="mt-1 text-slate-400">
          Real-time MEV detection on Base L2 — auto-refreshes every 5 seconds
        </p>
      </div>

      <StatsCards stats={stats} isLoading={statsLoading} />

      <div>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-white">Recent Events</h2>
          <span className="flex items-center gap-1.5 text-xs text-emerald-400">
            <span className="inline-block h-2 w-2 animate-pulse rounded-full bg-emerald-400" />
            Live
          </span>
        </div>
        <MEVFeed events={events?.items ?? []} isLoading={eventsLoading} />
      </div>
    </div>
  );
}
