import type { Stats } from "@/lib/api";

interface Props {
  stats: Stats | undefined;
  isLoading: boolean;
}

function Card({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
      <p className="text-xs text-slate-500 uppercase tracking-wide">{label}</p>
      <p className="mt-1 text-2xl font-bold text-white">{value}</p>
    </div>
  );
}

export function StatsCards({ stats, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="h-20 animate-pulse rounded-xl bg-slate-800" />
        ))}
      </div>
    );
  }
  if (!stats) return null;

  const sandwichCount = stats.by_type["SANDWICH"]?.count ?? 0;
  const frontrunCount = stats.by_type["FRONTRUN"]?.count ?? 0;
  const arbCount = stats.by_type["ARBITRAGE"]?.count ?? 0;

  return (
    <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
      <Card label="Total MEV Events" value={stats.total_events.toLocaleString()} />
      <Card label="Total ETH Extracted" value={`${stats.total_profit_eth.toFixed(4)} ETH`} />
      <Card label="Sandwiches / Frontruns" value={`${sandwichCount} / ${frontrunCount}`} />
      <Card label="Arbitrages" value={arbCount.toLocaleString()} />
    </div>
  );
}
