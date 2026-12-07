import { AlertTriangle, ArrowDown, ArrowUp, Star, Users } from "lucide-react";
import type { Insight } from "@/lib/mock-data";
import { IconBadge, type Tone } from "./ui";

const map = {
  up: { icon: ArrowUp, tone: "success" }, down: { icon: ArrowDown, tone: "pink" }, star: { icon: Star, tone: "warning" },
  people: { icon: Users, tone: "info" }, alert: { icon: AlertTriangle, tone: "warning" },
} as const satisfies Record<Insight["kind"], { icon: unknown; tone: Tone }>;

export function InsightList({ items, detailed }: { items: Insight[]; detailed?: boolean }) {
  return (
    <ul className="space-y-2.5">
      {items.map((it) => {
        const m = map[it.kind];
        return (
          <li key={it.title} className="flex gap-3 rounded-xl border border-border bg-secondary/40 p-3.5">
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
