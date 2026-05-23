"use client";

import {
  BriefcaseBusiness,
  type LucideIcon,
  Landmark,
  MessageSquareText,
  Newspaper,
  Route,
  Target
} from "lucide-react";

export type SignalGraphAction = "search" | "jobs" | "news" | "reddit" | "portals" | "queue";

const SIGNAL_GRAPH_NODES: Array<{
  action: SignalGraphAction;
  label: string;
  icon: LucideIcon;
  className?: string;
}> = [
  { action: "search", label: "Search", icon: Route, className: "graph-node-primary" },
  { action: "jobs", label: "Jobs", icon: BriefcaseBusiness },
  { action: "news", label: "News", icon: Newspaper },
  { action: "reddit", label: "Reddit", icon: MessageSquareText },
  { action: "portals", label: "Portals", icon: Landmark },
  { action: "queue", label: "Queue", icon: Target, className: "graph-node-save" }
] as const;

export function SignalGraph({ onSelect }: { onSelect: (action: SignalGraphAction) => void | Promise<void> }) {
  return (
    <div className="signal-graph" aria-label="Career signal graph">
      {SIGNAL_GRAPH_NODES.map((item) => {
        const Icon = item.icon;
        return (
          <button
            type="button"
            className={`graph-node ${item.className ?? ""}`}
            key={item.action}
            onClick={() => onSelect(item.action)}
            aria-label={`${item.label} signal`}
          >
            <Icon size={18} aria-hidden />
            <span>{item.label}</span>
          </button>
        );
      })}
      <span className="graph-edge edge-a" aria-hidden />
      <span className="graph-edge edge-b" aria-hidden />
      <span className="graph-edge edge-c" aria-hidden />
      <span className="graph-edge edge-d" aria-hidden />
      <span className="graph-edge edge-e" aria-hidden />
    </div>
  );
}
