import { createFileRoute, Link } from "@tanstack/react-router";
import { PieChart } from "lucide-react";
import { useState } from "react";
import { PlotlyChart } from "@/components/app/PlotlyChart";
import { EmptyState, ErrorState, LoadingState, PageHeader, Panel, Pill, PrimaryButton } from "@/components/app/ui";
import { useDataset } from "@/lib/dataset-context";
import type { PlotlyChartSpec } from "@/lib/dataset-types";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/visualizations")({
  head: () => ({
    meta: [
      { title: "Visualizations – AutoInsight AI" },
      { name: "description", content: "Automatically generated interactive Plotly charts from your dataset." },
      { property: "og:title", content: "Visualizations – AutoInsight AI" },
      { property: "og:description", content: "Automatically generated interactive Plotly charts from your dataset." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Viz,
});

type FilterGroup = "all" | "trends" | "distributions" | "relationships" | "quality";

const groupMatchers: Record<FilterGroup, (type: PlotlyChartSpec["type"]) => boolean> = {
  all: () => true,
  trends: (t) => t === "line" || t === "area",
  distributions: (t) => t === "bar" || t === "pie" || t === "histogram",
  relationships: (t) => t === "scatter" || t === "heatmap",
  quality: (t) => t === "box" || t === "missing",
};

const filterTabs: Array<{ id: FilterGroup; label: string }> = [
  { id: "all", label: "All Charts" },
  { id: "trends", label: "Trends" },
  { id: "distributions", label: "Distributions" },
  { id: "relationships", label: "Relationships" },
  { id: "quality", label: "Outliers & Missing" },
];

function Viz() {
  const { activeDataset, isLoading, error } = useDataset();
  const [filter, setFilter] = useState<FilterGroup>("all");

  if (isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader title="Visualizations" subtitle="Generating interactive Plotly charts from your dataset..." />
        <Panel title="Charts" icon={PieChart}>
          <LoadingState message="Building interactive visualizations..." />
        </Panel>
      </div>
    );
  }

  if (error && !activeDataset) {
    return (
      <div className="space-y-6">
        <PageHeader title="Visualizations" />
        <Panel title="Charts" icon={PieChart}>
          <ErrorState
            message={error}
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

  if (!activeDataset) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Visualizations"
          subtitle="Interactive Plotly charts generated automatically from your dataset"
          actions={
            <Link to="/upload">
              <PrimaryButton>Upload Dataset</PrimaryButton>
            </Link>
          }
        />
        <Panel title="Generated Charts" icon={PieChart}>
          <EmptyState
            icon={PieChart}
            title="Charts will appear after dataset analysis."
            description="Upload and analyze a CSV or Excel dataset to automatically generate bar, line, pie, histogram, scatter, box, correlation, and missing-value charts."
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

  const plotlyCharts = activeDataset.plotlyCharts ?? [];
  const filteredCharts = plotlyCharts.filter((c) => groupMatchers[filter](c.type));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Visualizations"
        subtitle={`${plotlyCharts.length} interactive Plotly chart${plotlyCharts.length === 1 ? "" : "s"} automatically generated from ${activeDataset.name}`}
        actions={
          plotlyCharts.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {filterTabs.map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setFilter(tab.id)}
                  className={cn(
                    "rounded-xl border px-3 py-1.5 text-xs font-medium transition",
                    filter === tab.id
                      ? "border-primary bg-primary/20 text-primary-glow"
                      : "border-border bg-secondary/40 text-muted-foreground hover:text-foreground",
                  )}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          ) : undefined
        }
      />
      {filteredCharts.length === 0 ? (
        <Panel title="Generated Charts" icon={PieChart}>
          <EmptyState
            icon={PieChart}
            title={
              plotlyCharts.length === 0
                ? "No charts could be generated for this dataset's schema."
                : "No charts match the selected category filter."
            }
            compact
          />
        </Panel>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          {filteredCharts.map((chart) => (
            <Panel
              key={chart.id}
              title={chart.title}
              icon={PieChart}
              action={<Pill tone="info">{chart.type.toUpperCase()}</Pill>}
            >
              {chart.subtitle && <p className="mb-2 text-xs text-muted-foreground">{chart.subtitle}</p>}
              <PlotlyChart figure={chart.figure} height={310} exportName={chart.title} showDownload />
            </Panel>
          ))}
        </div>
      )}
    </div>
  );
}
