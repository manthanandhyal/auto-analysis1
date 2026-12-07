import { createFileRoute, Link } from "@tanstack/react-router";
import { BrainCircuit, Gauge, TrendingUp, TriangleAlert } from "lucide-react";
import { TrendAreaChart } from "@/components/app/charts";
import { InsightList } from "@/components/app/InsightList";
import { PlotlyChart } from "@/components/app/PlotlyChart";
import { EmptyState, ErrorState, LoadingState, PageHeader, Panel, Pill, PrimaryButton, StatCard } from "@/components/app/ui";
import { useDataset } from "@/lib/dataset-context";

export const Route = createFileRoute("/insights")({
  head: () => ({
    meta: [
      { title: "AI Insights – AutoInsight AI" },
      { name: "description", content: "Trends, highest and lowest values, unusual patterns and data quality notes." },
      { property: "og:title", content: "AI Insights – AutoInsight AI" },
      { property: "og:description", content: "Trends, highest and lowest values, unusual patterns and data quality notes." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Insights,
});

function Insights() {
  const { activeDataset, isLoading, error } = useDataset();

  if (isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader title="AI Insights" subtitle="Analyzing patterns and anomalies..." />
        <Panel title="Intelligent Findings" icon={BrainCircuit}>
          <LoadingState message="Discovering insights in your dataset..." />
        </Panel>
      </div>
    );
  }

  if (error && !activeDataset) {
    return (
      <div className="space-y-6">
        <PageHeader title="AI Insights" />
        <Panel title="Intelligent Findings" icon={BrainCircuit}>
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
          title="AI Insights"
          subtitle="Automated trends, anomalies, and data quality findings"
          actions={
            <Link to="/upload">
              <PrimaryButton>Upload Dataset</PrimaryButton>
            </Link>
          }
        />
        <Panel title="Intelligent Findings" icon={BrainCircuit}>
          <EmptyState
            icon={BrainCircuit}
            title="Upload and analyze a dataset to discover intelligent insights."
            description="Key trends, anomalies, correlations, and recommendations will appear here after analysis."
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

  const summary = activeDataset.executiveSummary;
  const trendPlot = (activeDataset.plotlyCharts ?? []).find((c) => c.type === "line" || c.type === "area");

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Insights"
        subtitle={`Findings generated from ${activeDataset.name}`}
        actions={
          activeDataset.insightsMode ? (
            <Pill tone={activeDataset.insightsMode === "llm" ? "primary" : "info"}>
              {activeDataset.insightsMode === "llm" ? "LLM-Powered Insights" : "Calculated Analytical Engine"}
            </Pill>
          ) : undefined
        }
      />
      {summary && (
        <div className="relative overflow-hidden rounded-2xl bg-gradient-promo p-6 md:p-8">
          <BrainCircuit className="h-8 w-8 text-primary-glow" />
          <h2 className="mt-3 max-w-2xl text-xl font-semibold md:text-2xl">{summary.headline}</h2>
          {summary.subtext && <p className="mt-2 text-sm text-muted-foreground">{summary.subtext}</p>}
        </div>
      )}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          icon={TrendingUp}
          label="Trends & Correlations"
          value={String(summary?.trendsCount ?? activeDataset.insights.length)}
          tone="success"
        />
        <StatCard
          icon={TriangleAlert}
          label="Anomalies & Outliers"
          value={String(summary?.anomaliesCount ?? 0)}
          tone="warning"
        />
        <StatCard
          icon={Gauge}
          label="Data Quality Score"
          value={typeof summary?.confidence === "number" ? `${summary.confidence}%` : "—"}
          tone="info"
        />
      </div>
      <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
        <Panel title="All Insights">
          <InsightList items={activeDataset.insights} detailed />
        </Panel>
        <Panel title={trendPlot?.title ?? activeDataset.charts.trend?.title ?? "Trend Overview"} icon={TrendingUp}>
          {trendPlot ? (
            <PlotlyChart figure={trendPlot.figure} height={320} />
          ) : (
            <TrendAreaChart
              data={activeDataset.charts.trend?.data}
              valueLabel={activeDataset.charts.trend?.primaryLabel}
              height={320}
            />
          )}
        </Panel>
      </div>
    </div>
  );
}
