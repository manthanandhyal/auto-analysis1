import { AlertTriangle, ArrowDown, ArrowUp, Sparkles, Star, Users } from "lucide-react";
import type { Insight } from "@/lib/dataset-types";
import { EmptyState, IconBadge, type Tone } from "./ui";

const map = {
  up: { icon: ArrowUp, tone: "success" },
  down: { icon: ArrowDown, tone: "pink" },
  star: { icon: Star, tone: "warning" },
  people: { icon: Users, tone: "info" },
  alert: { icon: AlertTriangle, tone: "warning" },
} as const satisfies Record<Insight["kind"], { icon: unknown; tone: Tone }>;

export function InsightList({
  items,
  detailed,
  emptyTitle = "No insights available yet",
  emptyDescription = "Upload and analyze a dataset to discover intelligent insights.",
}: {
  items: Insight[];
  detailed?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
}) {
  if (items.length === 0) {
    return <EmptyState icon={Sparkles} title={emptyTitle} description={emptyDescription} compact />;
  }

  return (
    <ul className="space-y-2.5">
      {items.map((it) => {
        const m = map[it.kind];
        return (
          <li key={`${it.category}-${it.title}`} className="flex gap-3 rounded-xl border border-border bg-secondary/40 p-3.5">
            <IconBadge icon={m.icon} tone={m.tone} className="h-9 w-9" />
            <div>
              {detailed && <p className="mb-0.5 text-xs font-semibold uppercase tracking-wide text-primary-glow">{it.category}</p>}
              <p className="text-sm font-medium leading-snug">{it.title}</p>
              {detailed && <p className="mt-1 text-sm text-muted-foreground">{it.detail}</p>}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
