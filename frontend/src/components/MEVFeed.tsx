import type { MEVEvent } from "@/lib/api";
import { MEVTypeBadge } from "./MEVTypeBadge";

function shortHash(hash: string) {
  return `${hash.slice(0, 10)}…${hash.slice(-6)}`;
}

function EventCard({ event }: { event: MEVEvent }) {
  return (
    <a
      href={`/events/${event.tx_hash}`}
      className="block rounded-xl border border-slate-800 bg-slate-900 p-4 transition hover:border-slate-600"
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <MEVTypeBadge type={event.mev_type} />
          <span className="font-mono text-xs text-slate-400">
            {shortHash(event.tx_hash)}
          </span>
        </div>
        <span className="text-sm font-semibold text-emerald-400">
          +{event.profit_eth.toFixed(6)} ETH
        </span>
      </div>
      <div className="mt-2 flex items-center gap-4 text-xs text-slate-500">
        <span>Block #{event.block_number.toLocaleString()}</span>
        <span>Bot: {shortHash(event.bot_address)}</span>
        {event.victim_tx_hash && (
          <span>Victim: {shortHash(event.victim_tx_hash)}</span>
        )}
      </div>
    </a>
  );
}

interface Props {
  events: MEVEvent[];
  isLoading: boolean;
}

export function MEVFeed({ events, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="space-y-3">
        {[...Array(6)].map((_, i) => (
          <div key={i} className="h-20 animate-pulse rounded-xl bg-slate-800" />
        ))}
      </div>
    );
  }

  if (events.length === 0) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900 py-16 text-center text-slate-500">
        No MEV events detected yet. Scanner is running…
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {events.map((e) => (
        <EventCard key={`${e.tx_hash}-${e.id}`} event={e} />
      ))}
    </div>
  );
}
