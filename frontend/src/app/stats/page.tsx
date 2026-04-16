"use client";

import { useQuery } from "@tanstack/react-query";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { api } from "@/lib/api";
import { ProfitChart } from "@/components/ProfitChart";

const TYPE_COLORS: Record<string, string> = {
  SANDWICH: "#fbbf24",
  FRONTRUN: "#f87171",
  ARBITRAGE: "#a78bfa",
  BACKRUN: "#4ade80",
};

export default function StatsPage() {
  const { data: stats, isLoading } = useQuery({
    queryKey: ["stats"],
    queryFn: api.stats,
    refetchInterval: 30_000,
  });

  const { data: blocks } = useQuery({
    queryKey: ["blocks"],
    queryFn: () => api.blocks(30),
    refetchInterval: 30_000,
  });

  if (isLoading) {
    return <div className="animate-pulse text-slate-500">Loading stats…</div>;
  }

  if (!stats) return null;

  const pieData = Object.entries(stats.by_type).map(([type, val]) => ({
    name: type,
    value: val.count,
  }));

  const chartData = (blocks?.items ?? [])
    .slice()
    .reverse()
    .map((b) => ({
      block: `#${b.block_number}`,
      profit: b.profit_eth,
    }));

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-white">Analytics</h1>
        <p className="mt-1 text-slate-400">
          Aggregate MEV statistics across detected events
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {/* Donut chart */}
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="mb-4 text-sm font-semibold text-slate-300">
            MEV by Type
          </h2>
          {pieData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={90}
                  paddingAngle={3}
                  dataKey="value"
                  label={({ name, percent }) =>
                    `${name} ${(percent * 100).toFixed(0)}%`
                  }
                  labelLine={false}
                >
                  {pieData.map((entry) => (
                    <Cell
                      key={entry.name}
                      fill={TYPE_COLORS[entry.name] ?? "#64748b"}
                    />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    background: "#0f172a",
                    border: "1px solid #1e293b",
                    borderRadius: 8,
                  }}
                  labelStyle={{ color: "#94a3b8" }}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <p className="py-12 text-center text-slate-600">No data yet</p>
          )}
        </div>

        {/* Profit over time */}
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="mb-4 text-sm font-semibold text-slate-300">
            Profit per Block (ETH)
          </h2>
          {chartData.length > 0 ? (
            <ProfitChart data={chartData} />
          ) : (
            <p className="py-12 text-center text-slate-600">No block data yet</p>
          )}
        </div>
      </div>

      {/* Top bots */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">
        <h2 className="mb-4 text-sm font-semibold text-slate-300">
          Top MEV Bots
        </h2>
        {stats.top_bots.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-left text-xs text-slate-500">
                  <th className="pb-2 font-medium">Bot Address</th>
                  <th className="pb-2 font-medium text-right">Events</th>
                  <th className="pb-2 font-medium text-right">Total Profit</th>
                </tr>
              </thead>
              <tbody>
                {stats.top_bots.map((bot) => (
                  <tr
                    key={bot.bot_address}
                    className="border-b border-slate-800/50"
                  >
                    <td className="py-2.5 font-mono text-xs text-slate-300">
                      {bot.bot_address}
                    </td>
                    <td className="py-2.5 text-right text-slate-400">
                      {bot.event_count}
                    </td>
                    <td className="py-2.5 text-right text-emerald-400">
                      {bot.total_profit_eth.toFixed(6)} ETH
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-center text-slate-600">No bot data yet</p>
        )}
      </div>
    </div>
  );
}
