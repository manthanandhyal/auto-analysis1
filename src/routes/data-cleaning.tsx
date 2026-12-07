import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowRight, CheckCircle2, Columns3, Copy, Eraser, FlaskConical, ListChecks, RotateCcw, Sparkle, Wand2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { toast } from "sonner";
import { EmptyState, ErrorState, GhostButton, LoadingState, PageHeader, Panel, Pill, PrimaryButton, StatCard } from "@/components/app/ui";
import { useDataset } from "@/lib/dataset-context";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/data-cleaning")({
  head: () => ({
    meta: [
      { title: "Data Cleaning – AutoInsight AI" },
      { name: "description", content: "Fix missing values, remove duplicates and standardize columns automatically." },
      { property: "og:title", content: "Data Cleaning – AutoInsight AI" },
      { property: "og:description", content: "Fix missing values, remove duplicates and standardize columns automatically." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Cleaning,
});

function Cleaning() {
  const { activeDataset, isLoading, error, applyCleaningFixes, resetCleaning } = useDataset();
  const [selected, setSelected] = useState<string[]>([]);
  const [includedColumns, setIncludedColumns] = useState<string[]>([]);

  useEffect(() => {
    if (activeDataset) {
      setSelected(activeDataset.cleaningSteps.map((s) => s.id));
      setIncludedColumns(activeDataset.columns);
    } else {
      setSelected([]);
      setIncludedColumns([]);
    }
  }, [activeDataset]);

  if (isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader title="Data Cleaning" subtitle="Analyzing data quality issues..." />
        <Panel title="Data Quality">
          <LoadingState message="Processing cleaning operations..." />
        </Panel>
      </div>
    );
  }

  if (!activeDataset) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Data Cleaning"
          subtitle="Upload a dataset to inspect missing values, duplicates, and recommended fixes."
          actions={
            <Link to="/upload">
              <PrimaryButton>Upload Dataset</PrimaryButton>
            </Link>
          }
        />
        <Panel title="Data Quality Check" icon={FlaskConical}>
          <EmptyState
            icon={Eraser}
            title="No dataset loaded for cleaning."
            description="Upload a CSV or Excel file to detect missing values, duplicate rows, inconsistent text, type conversions, and outliers."
            action={
              <Link to="/upload">
                <PrimaryButton>Upload Dataset</PrimaryButton>
              </Link>
            }
          />
        </Panel>
      </div>
    );
  }

  const steps = activeDataset.cleaningSteps;
  const missingByColumn = activeDataset.missingByColumn;
  const cleaningSummary = activeDataset.cleaningSummary;
  const columnsFiltered = includedColumns.length > 0 && includedColumns.length < activeDataset.columns.length;

  const handleApply = async () => {
    if (includedColumns.length === 0) {
      toast.error("Please keep at least one column selected.");
      return;
    }
    const ok = await applyCleaningFixes(selected, columnsFiltered ? includedColumns : undefined);
    if (ok) {
      toast.success("Selected cleaning operations applied.");
    }
  };

  const handleReset = async () => {
    const ok = await resetCleaning();
    if (ok) {
      toast.success("Restored original uploaded dataset.");
    }
  };

  const toggleColumn = (col: string) => {
    setIncludedColumns((prev) => {
      if (prev.includes(col)) {
        if (prev.length <= 1) return prev;
        return prev.filter((c) => c !== col);
      }
      return [...prev, col];
    });
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Data Cleaning"
        subtitle={`${activeDataset.name} · review and confirm operations before modifying`}
        actions={
          <>
            {cleaningSummary && (
              <GhostButton disabled={isLoading} onClick={() => void handleReset()}>
                <RotateCcw className="h-4 w-4" />
                Reset to Original
              </GhostButton>
            )}
            <PrimaryButton
              disabled={(selected.length === 0 && !columnsFiltered) || isLoading}
              onClick={() => void handleApply()}
            >
              <Wand2 className="h-4 w-4" />
              Apply selected fixes
            </PrimaryButton>
          </>
        }
      />
      {error && (
        <Panel title="Cleaning status">
          <ErrorState message={error} />
        </Panel>
      )}
      {cleaningSummary && (
        <Panel
          title="Before & After Data Quality Summary"
          icon={Sparkle}
          action={<Pill tone="success">Original preserved</Pill>}
        >
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-border bg-secondary/40 p-3.5">
              <p className="text-xs text-muted-foreground">Rows</p>
              <p className="mt-1 flex items-center gap-2 font-display text-lg font-semibold">
                <span>{cleaningSummary.before.rowCount.toLocaleString()}</span>
                <ArrowRight className="h-4 w-4 text-primary-glow" />
                <span className="text-success">{cleaningSummary.after.rowCount.toLocaleString()}</span>
              </p>
            </div>
            <div className="rounded-xl border border-border bg-secondary/40 p-3.5">
              <p className="text-xs text-muted-foreground">Missing Cells</p>
              <p className="mt-1 flex items-center gap-2 font-display text-lg font-semibold">
                <span>{cleaningSummary.before.missingCount.toLocaleString()}</span>
                <ArrowRight className="h-4 w-4 text-primary-glow" />
                <span className="text-success">{cleaningSummary.after.missingCount.toLocaleString()}</span>
              </p>
            </div>
            <div className="rounded-xl border border-border bg-secondary/40 p-3.5">
              <p className="text-xs text-muted-foreground">Duplicate Rows</p>
              <p className="mt-1 flex items-center gap-2 font-display text-lg font-semibold">
                <span>{cleaningSummary.before.duplicateCount.toLocaleString()}</span>
                <ArrowRight className="h-4 w-4 text-primary-glow" />
                <span className="text-success">{cleaningSummary.after.duplicateCount.toLocaleString()}</span>
              </p>
            </div>
            <div className="rounded-xl border border-border bg-secondary/40 p-3.5">
              <p className="text-xs text-muted-foreground">Quality Score</p>
              <p className="mt-1 flex items-center gap-2 font-display text-lg font-semibold">
                <span>{cleaningSummary.before.qualityScore}%</span>
                <ArrowRight className="h-4 w-4 text-primary-glow" />
                <span className="text-success">{cleaningSummary.after.qualityScore}%</span>
              </p>
            </div>
          </div>
          {cleaningSummary.appliedSteps.length > 0 && (
            <ul className="mt-4 flex flex-wrap gap-2">
              {cleaningSummary.appliedSteps.map((step) => (
                <li key={step}>
                  <Pill tone="info">{step}</Pill>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      )}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          icon={Eraser}
          label="Missing values"
          value={activeDataset.missingCount.toLocaleString()}
          sub={
            typeof activeDataset.missingPercentage === "number"
              ? `(${activeDataset.missingPercentage}%)`
              : undefined
          }
          tone="warning"
        />
        <StatCard
          icon={Copy}
          label="Duplicates"
          value={activeDataset.duplicateCount.toLocaleString()}
          sub={
            typeof activeDataset.duplicatePercentage === "number"
              ? `(${activeDataset.duplicatePercentage}%)`
              : undefined
          }
          tone="pink"
        />
        <StatCard
          icon={Sparkle}
          label="Quality score"
          value={typeof activeDataset.qualityScore === "number" ? `${activeDataset.qualityScore}%` : "—"}
          tone="success"
        />
      </div>
      <Panel
        title="Column Filtering"
        icon={Columns3}
        action={
          <span className="text-xs text-muted-foreground">
            {includedColumns.length} of {activeDataset.columns.length} selected
          </span>
        }
      >
        <div className="flex flex-wrap gap-2">
          {activeDataset.columns.map((col) => {
            const kept = includedColumns.includes(col);
            return (
              <button
                key={col}
                type="button"
                onClick={() => toggleColumn(col)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium transition",
                  kept
                    ? "border-primary/50 bg-primary/15 text-foreground"
                    : "border-border bg-secondary/30 text-muted-foreground line-through opacity-65",
                )}
              >
                <CheckCircle2 className={cn("h-3.5 w-3.5", kept ? "text-primary-glow" : "text-muted-foreground")} />
                {col}
              </button>
            );
          })}
        </div>
      </Panel>
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Recommended Fixes" icon={ListChecks}>
          {steps.length === 0 ? (
            <EmptyState
              icon={CheckCircle2}
              title="No cleaning fixes required."
              description="No missing values, duplicates, inconsistent text, or outlier issues remain."
              tone="success"
              compact
            />
          ) : (
            <ul className="space-y-2.5">
              {steps.map((s) => {
                const active = selected.includes(s.id);
                return (
                  <li key={s.id}>
                    <button
                      onClick={() => setSelected((o) => (active ? o.filter((x) => x !== s.id) : [...o, s.id]))}
                      className={cn(
                        "flex w-full items-start gap-3 rounded-xl border p-3.5 text-left transition",
                        active ? "border-primary/50 bg-primary/10" : "border-border bg-secondary/30",
                      )}
                    >
                      <CheckCircle2
                        className={cn("mt-0.5 h-5 w-5 shrink-0", active ? "text-primary-glow" : "text-muted-foreground")}
                      />
                      <span className="min-w-0 flex-1">
                        <span className="flex items-center gap-2">
                          <span className="text-sm font-medium">{s.title}</span>
                          {s.category && <Pill tone="info">{s.category}</Pill>}
                        </span>
                        <span className="mt-0.5 block text-sm text-muted-foreground">{s.desc}</span>
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </Panel>
        <Panel title="Missing Values by Column">
          {missingByColumn.length === 0 ? (
            <EmptyState icon={Eraser} title="No missing values detected across columns." compact />
          ) : (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={missingByColumn} layout="vertical" margin={{ left: 10 }}>
                <XAxis type="number" stroke="var(--muted-foreground)" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis
                  dataKey="column"
                  type="category"
                  stroke="var(--muted-foreground)"
                  fontSize={12}
                  tickLine={false}
                  axisLine={false}
                  width={90}
                />
                <Tooltip
                  contentStyle={{ background: "var(--popover)", border: "1px solid var(--border)", borderRadius: 12 }}
                  cursor={{ fill: "oklch(1 0 0 / 4%)" }}
                />
                <Bar dataKey="missing" fill="var(--chart-4)" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </Panel>
      </div>
    </div>
  );
}
