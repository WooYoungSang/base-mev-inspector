"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { MEVTypeBadge } from "@/components/MEVTypeBadge";

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1 border-b border-slate-800 py-3 sm:flex-row sm:items-start">
      <dt className="w-40 shrink-0 text-sm text-slate-500">{label}</dt>
      <dd className="break-all font-mono text-sm text-slate-200">{value}</dd>
    </div>
  );
}

export default function EventDetailPage({
  params,
}: {
  params: { tx_hash: string };
}) {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["event", params.tx_hash],
    queryFn: () => api.eventDetail(params.tx_hash),
  });

  if (isLoading) {
    return <div className="animate-pulse text-slate-500">Loading…</div>;
  }

  if (isError || !data) {
    return (
      <div className="rounded-xl border border-red-900 bg-red-950 p-6 text-red-300">
        Event not found for tx hash: {params.tx_hash}
      </div>
    );
  }

  let meta: Record<string, unknown> = {};
  try {
    meta = JSON.parse(data.metadata || "{}");
  } catch {
    // ignore parse errors
  }

  return (
    <div className="space-y-6">
      <div>
        <a href="/events" className="text-sm text-indigo-400 hover:text-indigo-300">
          ← Back to Events
        </a>
        <div className="mt-3 flex items-center gap-3">
          <h1 className="text-2xl font-bold text-white">Event Detail</h1>
          <MEVTypeBadge type={data.mev_type} />
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900 px-4">
        <dl>
          <Row label="Tx Hash" value={data.tx_hash} />
          <Row label="Block" value={`#${data.block_number.toLocaleString()}`} />
          <Row label="MEV Type" value={<MEVTypeBadge type={data.mev_type} />} />
          <Row label="Bot Address" value={data.bot_address} />
          {data.victim_tx_hash && (
            <Row label="Victim Tx" value={data.victim_tx_hash} />
          )}
          <Row
            label="Profit"
            value={
              <span className="text-emerald-400">
                +{data.profit_eth.toFixed(8)} ETH
              </span>
            }
          />
          <Row label="Detected At" value={new Date(data.detected_at).toLocaleString()} />
        </dl>
      </div>

      {Object.keys(meta).length > 0 && (
        <div>
          <h2 className="mb-2 text-sm font-medium text-slate-400">Metadata</h2>
          <pre className="overflow-auto rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs text-slate-300">
            {JSON.stringify(meta, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
