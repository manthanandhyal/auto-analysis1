import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

const tones = {
  primary: "bg-primary/15 text-primary-glow",
  info: "bg-info/15 text-info",
  warning: "bg-warning/15 text-warning",
  pink: "bg-pink/15 text-pink",
  success: "bg-success/15 text-success",
  cyan: "bg-cyan/15 text-cyan",
} as const;
export type Tone = keyof typeof tones;

export function IconBadge({ icon: Icon, tone = "primary", className }: { icon: LucideIcon; tone?: Tone | undefined; className?: string }) {
  return <span className={cn("flex h-11 w-11 shrink-0 items-center justify-center rounded-xl", tones[tone], className)}><Icon className="h-5 w-5" /></span>;
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
      <div>
        <h1 className="text-2xl font-semibold md:text-3xl">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-muted-foreground">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

export function StatCard({ icon, label, value, sub, tone }: { icon: LucideIcon; label: string; value: string; sub?: string; tone?: Tone }) {
  return (
    <div className="glass flex items-center gap-4 p-4 md:p-5">
      <IconBadge icon={icon} tone={tone} />
      <div className="min-w-0">
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className="font-display text-2xl font-semibold">{value}{sub && <span className="ml-1 text-sm font-medium text-muted-foreground">{sub}</span>}</p>
      </div>
    </div>
  );
}

export function Panel({ title, icon: Icon, action, children, className }: { title: string; icon?: LucideIcon; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={cn("glass p-4 md:p-5", className)}>
      <div className="mb-4 flex items-center gap-2.5">
        {Icon && <Icon className="h-5 w-5 text-primary-glow" />}
        <h3 className="font-display text-base font-semibold">{title}</h3>
        {action && <div className="ml-auto">{action}</div>}
      </div>
      {children}
    </section>
  );
}

export function PrimaryButton({ children, className, ...p }: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button {...p} className={cn("inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-primary px-4 py-2.5 text-sm font-semibold text-primary-foreground shadow-glow transition hover:opacity-90 disabled:opacity-50", className)}>{children}</button>;
}
export function GhostButton({ children, className, ...p }: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button {...p} className={cn("inline-flex items-center justify-center gap-2 rounded-xl border border-border bg-secondary/60 px-4 py-2.5 text-sm font-medium transition hover:bg-secondary", className)}>{children}</button>;
}
export function Pill({ children, tone = "success" }: { children: ReactNode; tone?: Tone }) {
  return <span className={cn("inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold", tones[tone])}>{children}</span>;
}
