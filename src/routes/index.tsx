import { createFileRoute, Link } from "@tanstack/react-router";
import { AlertTriangle, BarChart3, Columns3, Database, FileSpreadsheet, Rows3, TrendingUp } from "lucide-react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { CategoryBarChart, TrendAreaChart } from "@/components/app/charts";
import { InsightList } from "@/components/app/InsightList";
import { PlotlyChart } from "@/components/app/PlotlyChart";
import { EmptyState, LoadingState, PageHeader, Panel, Pill, PrimaryButton, StatCard } from "@/components/app/ui";
import { useDataset } from "@/lib/dataset-context";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Overview – AutoInsight AI" },
      { name: "description", content: "Your analytics workspace at a glance: datasets, rows processed and recent analyses." },
      { property: "og:title", content: "Overview – AutoInsight AI" },
      { property: "og:description", content: "Your analytics workspace at a glance: datasets, rows processed and recent analyses." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Overview,
});

function Overview() {
  const { activeDataset, history, weeklyActivity, totalMissingFixed, isLoading, settings } = useDataset();

  const totalRows = history.reduce((sum, item) => sum + item.rows, 0);
  const totalCols = history.reduce((sum, item) => sum + item.cols, 0);
  const hasAnyData = Boolean(activeDataset) || history.length > 0;

  const firstName = settings.fullName.trim().split(/\s+/)[0];
  const pageTitle = hasAnyData && firstName ? `Welcome back, ${firstName}` : "Welcome to AutoInsight AI";
  const pageSubtitle = hasAnyData
    ? "Here's what's happening across your datasets."
    : "Upload your first dataset to start exploring your data.";

  const plotlyCharts = activeDataset?.plotlyCharts ?? [];
  const primaryTrendPlot =
    plotlyCharts.find((c) => c.type === "line" || c.type === "area") ??
    plotlyCharts.find((c) => c.type === "histogram");
  const primaryCategoryPlot =
    plotlyCharts.find((c) => c.type === "bar") ??
    plotlyCharts.find((c) => c.type === "pie") ??
    plotlyCharts.find((c) => c.id !== primaryTrendPlot?.id);

  if (isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader
          title={pageTitle}
          subtitle={pageSubtitle}
          actions={
            <Link to="/upload">
              <PrimaryButton>New Analysis</PrimaryButton>
            </Link>
          }
        />
        <Panel title="Workspace Status">
          <LoadingState message="Analyzing dataset..." />
        </Panel>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={pageTitle}
        subtitle={pageSubtitle}
        actions={
          <Link to="/upload">
            <PrimaryButton>New Analysis</PrimaryButton>
          </Link>
        }
      />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon={Database} label="Datasets Analyzed" value={history.length.toLocaleString()} />
        <StatCard icon={Rows3} label="Rows Processed" value={totalRows.toLocaleString()} tone="info" />
        <StatCard icon={Columns3} label="Total Columns" value={totalCols.toLocaleString()} tone="cyan" />
        <StatCard icon={AlertTriangle} label="Missing Values Fixed" value={totalMissingFixed.toLocaleString()} tone="warning" />
      </div>
      <div className="grid gap-6 xl:grid-cols-3">
        <Panel
          title={primaryTrendPlot?.title ?? activeDataset?.charts.trend?.title ?? "Dataset Trends"}
          icon={TrendingUp}
          className="xl:col-span-2"
          action={
            activeDataset ? (
              <Link to="/visualizations" className="text-xs text-primary-glow hover:underline">
                All charts
              </Link>
            ) : undefined
          }
        >
          {primaryTrendPlot ? (
            <PlotlyChart figure={primaryTrendPlot.figure} height={280} exportName={primaryTrendPlot.title} showDownload />
          ) : (
            <TrendAreaChart
              data={activeDataset?.charts.trend?.data}
              valueLabel={activeDataset?.charts.trend?.primaryLabel}
              height={260}
            />
          )}
        </Panel>
        <Panel title="Weekly Activity" icon={BarChart3}>
          {weeklyActivity.length === 0 ? (
            <EmptyState
              icon={BarChart3}
              title="No activity recorded yet."
              description="Activity will appear once datasets are analyzed."
              compact
            />
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={weeklyActivity}>
                <XAxis dataKey="day" stroke="var(--muted-foreground)" fontSize={12} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{ background: "var(--popover)", border: "1px solid var(--border)", borderRadius: 12 }}
                  cursor={{ fill: "oklch(1 0 0 / 4%)" }}
                />
                <Bar dataKey="datasets" fill="var(--chart-1)" radius={[6, 6, 0, 0]} />
                <Bar dataKey="rows" fill="var(--chart-3)" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </Panel>
      </div>
      <div className="grid gap-6 xl:grid-cols-3">
        <Panel title="Recent Analysis History" icon={FileSpreadsheet} className="xl:col-span-2">
          {history.length === 0 ? (
            <EmptyState
              icon={FileSpreadsheet}
              title="No analysis history available."
              description="Upload your first dataset to start exploring your data."
              compact
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-left text-muted-foreground">
                  <tr>
                    <th className="pb-3 font-medium">Dataset</th>
                    <th className="pb-3 font-medium">Rows</th>
                    <th className="pb-3 font-medium">Columns</th>
                    <th className="pb-3 font-medium">Date</th>
                    <th className="pb-3 font-medium">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {history.map((h) => (
                    <tr key={h.id} className="border-t border-border">
                      <td className="py-3">
                        <Link to="/data-overview" className="flex items-center gap-2 font-medium hover:text-primary-glow">
                          <FileSpreadsheet className="h-4 w-4 text-success" />
                          {h.name}
                        </Link>
                      </td>
                      <td>{h.rows.toLocaleString()}</td>
                      <td>{h.cols}</td>
                      <td className="text-muted-foreground">{h.uploadedAt}</td>
                      <td>
                        <Pill tone={h.status === "Completed" ? "success" : h.status === "Failed" ? "pink" : "info"}>
                          {h.status}
                        </Pill>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
        <Panel
          title="Latest AI Insights"
          action={
            <Link to="/insights" className="text-xs text-primary-glow hover:underline">
              View all
            </Link>
          }
        >
          <InsightList items={(activeDataset?.insights ?? []).slice(0, 3)} />
        </Panel>
      </div>
      <Panel
        title={primaryCategoryPlot?.title ?? activeDataset?.charts.categoryBreakdown?.title ?? "Category Distribution"}
      >
        {primaryCategoryPlot ? (
          <PlotlyChart figure={primaryCategoryPlot.figure} height={280} exportName={primaryCategoryPlot.title} showDownload />
        ) : (
          <CategoryBarChart data={activeDataset?.charts.categoryBreakdown?.data} />
        )}
      </Panel>
    </div>
  );
}
