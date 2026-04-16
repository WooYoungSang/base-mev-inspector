const TYPE_CONFIG: Record<string, { label: string; emoji: string; classes: string }> = {
  SANDWICH: {
    label: "Sandwich",
    emoji: "🥪",
    classes: "bg-yellow-900/50 text-yellow-300 border border-yellow-700",
  },
  FRONTRUN: {
    label: "Frontrun",
    emoji: "🏃",
    classes: "bg-red-900/50 text-red-300 border border-red-700",
  },
  ARBITRAGE: {
    label: "Arbitrage",
    emoji: "🔄",
    classes: "bg-purple-900/50 text-purple-300 border border-purple-700",
  },
  BACKRUN: {
    label: "Backrun",
    emoji: "↩️",
    classes: "bg-green-900/50 text-green-300 border border-green-700",
  },
};

export function MEVTypeBadge({ type }: { type: string }) {
  const cfg = TYPE_CONFIG[type] ?? {
    label: type,
    emoji: "❓",
    classes: "bg-slate-800 text-slate-300 border border-slate-600",
  };
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${cfg.classes}`}
    >
      <span>{cfg.emoji}</span>
      <span>{cfg.label}</span>
    </span>
  );
}
