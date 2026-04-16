"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { MEVFeed } from "@/components/MEVFeed";

const MEV_TYPES = ["ALL", "SANDWICH", "FRONTRUN", "BACKRUN", "ARBITRAGE"];

export default function EventsPage() {
  const [selectedType, setSelectedType] = useState("ALL");

  const { data, isLoading } = useQuery({
    queryKey: ["events", selectedType],
    queryFn: () =>
      api.events({
        type: selectedType === "ALL" ? undefined : selectedType,
        limit: 50,
      }),
    refetchInterval: 10_000,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-white">MEV Events</h1>
        <p className="mt-1 text-slate-400">Browse and filter detected MEV events</p>
      </div>

      <div className="flex flex-wrap gap-2">
        {MEV_TYPES.map((type) => (
          <button
            key={type}
            onClick={() => setSelectedType(type)}
            className={`rounded-full px-4 py-1.5 text-sm font-medium transition ${
              selectedType === type
                ? "bg-indigo-600 text-white"
                : "bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white"
            }`}
          >
            {type === "ALL" ? "All Types" : type}
          </button>
        ))}
      </div>

      <div className="text-sm text-slate-500">
        {data && `${data.total} events`}
      </div>

      <MEVFeed events={data?.items ?? []} isLoading={isLoading} />
    </div>
  );
}
