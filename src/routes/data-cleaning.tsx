import { createFileRoute } from "@tanstack/react-router";
import { CheckCircle2, Copy, Eraser, ListChecks, Sparkle, Wand2 } from "lucide-react";
import { useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { PageHeader, Panel, PrimaryButton, StatCard } from "@/components/app/ui";
import { missingByColumn } from "@/lib/mock-data";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/data-cleaning")({
  head: () => ({ meta: [
    { title: "Data Cleaning – AutoInsight AI" }, { name: "description", content: "Fix missing values, remove duplicates and standardize columns automatically." },
    { property: "og:title", content: "Data Cleaning – AutoInsight AI" }, { property: "og:description", content: "Fix missing values, remove duplicates and standardize columns automatically." },
    { property: "og:type", content: "website" }, { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: Cleaning,
});

const steps = [
  { id: "dup", title: "Remove 32 duplicate rows", desc: "Exact duplicates on all 12 columns." },
  { id: "region", title: "Fill 60 missing Region values", desc: "Use most frequent value per customer (mode)." },
  { id: "profit", title: "Impute 48 missing Profit values", desc: "Median profit by product category." },
  { id: "disc", title: "Fill 12 missing Discount values", desc: "Set to 0% where no promotion applied." },
  { id: "date", title: "Standardize date formats", desc: "Convert 214 mixed dates to YYYY-MM-DD." },
];

function Cleaning() {
  const [on, setOn] = useState<string[]>(steps.map((s) => s.id));
  const [done, setDone] = useState(false);
  return (
    <div className="space-y-6">
      <PageHeader title="Data Cleaning" subtitle="Sales_Data.xlsx · recommended fixes" actions={<PrimaryButton onClick={() => setDone(true)}><Wand2 className="h-4 w-4" />{done ? "Cleaning applied" : "Apply selected fixes"}</PrimaryButton>} />
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard icon={Eraser} label="Missing values" value={done ? "0" : "120"} tone="warning" />
        <StatCard icon={Copy} label="Duplicates" value={done ? "0" : "32"} tone="pink" />
        <StatCard icon={Sparkle} label="Quality score" value={done ? "99%" : "94%"} tone="success" />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Recommended Fixes" icon={ListChecks}>
          <ul className="space-y-2.5">{steps.map((s) => {
            const active = on.includes(s.id);
            return (
              <li key={s.id}><button onClick={() => setOn((o) => active ? o.filter((x) => x !== s.id) : [...o, s.id])}
                className={cn("flex w-full items-start gap-3 rounded-xl border p-3.5 text-left transition", active ? "border-primary/50 bg-primary/10" : "border-border bg-secondary/30")}>
                <CheckCircle2 className={cn("mt-0.5 h-5 w-5 shrink-0", active ? (done ? "text-success" : "text-primary-glow") : "text-muted-foreground")} />
                <span><span className="block text-sm font-medium">{s.title}</span><span className="text-sm text-muted-foreground">{s.desc}</span></span>
              </button></li>);
          })}</ul>
        </Panel>
        <Panel title="Missing Values by Column">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={missingByColumn.map((m) => ({ ...m, missing: done ? 0 : m.missing }))} layout="vertical" margin={{ left: 10 }}>
              <XAxis type="number" stroke="var(--muted-foreground)" fontSize={12} tickLine={false} axisLine={false} />
              <YAxis dataKey="column" type="category" stroke="var(--muted-foreground)" fontSize={12} tickLine={false} axisLine={false} width={70} />
              <Tooltip contentStyle={{ background: "var(--popover)", border: "1px solid var(--border)", borderRadius: 12 }} cursor={{ fill: "oklch(1 0 0 / 4%)" }} />
              <Bar dataKey="missing" fill="var(--chart-4)" radius={[0, 6, 6, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Panel>
      </div>
    </div>
  );
}
