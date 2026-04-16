const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "";

export interface MEVEvent {
  id?: number;
  tx_hash: string;
  block_number: number;
  mev_type: "SANDWICH" | "FRONTRUN" | "BACKRUN" | "ARBITRAGE";
  bot_address: string;
  victim_tx_hash: string | null;
  profit_eth: number;
  detected_at: string;
  metadata: string;
}

export interface BlockSummary {
  block_number: number;
  mev_count: number;
  profit_eth: number;
}

export interface TypeBreakdown {
  count: number;
  profit_eth: number;
}

export interface BotStat {
  bot_address: string;
  event_count: number;
  total_profit_eth: number;
}

export interface Stats {
  total_events: number;
  total_profit_eth: number;
  by_type: Record<string, TypeBreakdown>;
  top_bots: BotStat[];
}

export interface EventListResponse {
  items: MEVEvent[];
  total: number;
}

export interface BlockListResponse {
  items: BlockSummary[];
  total: number;
}

async function apiFetch<T>(path: string): Promise<T> {
  const url = `${BASE_URL}/api${path}`;
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) throw new Error(`API ${res.status}: ${path}`);
  return res.json() as Promise<T>;
}

export const api = {
  events: (params?: { type?: string; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.type) q.set("type", params.type);
    if (params?.limit) q.set("limit", String(params.limit));
    const qs = q.toString() ? `?${q}` : "";
    return apiFetch<EventListResponse>(`/events${qs}`);
  },

  eventDetail: (txHash: string) =>
    apiFetch<MEVEvent>(`/events/${txHash}`),

  blocks: (limit = 20) =>
    apiFetch<BlockListResponse>(`/blocks?limit=${limit}`),

  stats: () => apiFetch<Stats>("/stats"),

  health: () => apiFetch<{ status: string; db_event_count: number }>("/health"),
};
