import { createFileRoute, Link } from "@tanstack/react-router";
import { AlertTriangle, BarChart2, Layers, LineChart, ScatterChart as ScatterIcon, Sigma } from "lucide-react";
import { CorrelationHeatmap, HistogramChart, ScatterPlot } from "@/components/app/charts";
import { PlotlyChart } from "@/components/app/PlotlyChart";
import { EmptyState, ErrorState, LoadingState, PageHeader, Panel, Pill, PrimaryButton } from "@/components/app/ui";
import { useDataset } from "@/lib/dataset-context";

export const Route = createFileRoute("/eda")({
  head: () => ({
    meta: [
      { title: "EDA & Statistics – AutoInsight AI" },
      { name: "description", content: "Statistical summary, distributions and correlations for every column." },
      { property: "og:title", content: "EDA & Statistics – AutoInsight AI" },
      { property: "og:description", content: "Statistical summary, distributions and correlations for every column." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Eda,
});

function Eda() {
  const { activeDataset, isLoading, error } = useDataset();

  if (isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader title="EDA & Statistics" subtitle="Computing statistical summary..." />
        <Panel title="Statistical Summary" icon={Sigma}>
          <LoadingState message="Calculating descriptive statistics..." />
        </Panel>
      </div>
    );
  }

  if (error && !activeDataset) {
    return (
      <div className="space-y-6">
        <PageHeader title="EDA & Statistics" />
        <Panel title="Statistical Summary" icon={Sigma}>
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
          title="EDA & Statistics"
          subtitle="Descriptive statistics, distributions, and correlations will appear here."
          actions={
            <Link to="/upload">
              <PrimaryButton>Upload Dataset</PrimaryButton>
            </Link>
          }
        />
        <Panel title="Statistical Summary" icon={Sigma}>
          <EmptyState
            icon={LineChart}
            title="No statistical analysis available yet."
            description="Upload and analyze a dataset to view column statistics, distributions, outlier detection, and correlations."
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
  const histChart = plotlyCharts.find((c) => c.type === "histogram");
  const scatterChart = plotlyCharts.find((c) => c.type === "scatter");
  const boxChart = plotlyCharts.find((c) => c.type === "box");
  const heatmapChart = plotlyCharts.find((c) => c.type === "heatmap");
  const missingChart = plotlyCharts.find((c) => c.type === "missing");
  const outliers = activeDataset.outliers ?? [];

  return (
    <div className="space-y-6">
      <PageHeader title="EDA & Statistics" subtitle={`Descriptive statistics for ${activeDataset.name}`} />
      <Panel title="Statistical Summary" icon={Sigma}>
        {activeDataset.statsSummary.length === 0 ? (
          <EmptyState icon={Sigma} title="No statistical analysis available yet." compact />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full whitespace-nowrap text-sm">
              <thead className="text-left text-muted-foreground">
                <tr>
                  {["Column", "Type", "Mean", "Median", "Mode", "Std Dev", "Min", "Max", "Missing", "Outliers"].map(
                    (h) => (
                      <th key={h} className="px-3 pb-3 font-medium">
                        {h}
                      </th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {activeDataset.statsSummary.map((r) => (
                  <tr key={r.column} className="border-t border-border">
                    <td className="px-3 py-3 font-medium">{r.column}</td>
                    <td className="px-3 text-muted-foreground">{r.type}</td>
                    <td className="px-3">{r.mean}</td>
                    <td className="px-3">{r.median}</td>
                    <td className="px-3">{r.mode ?? "—"}</td>
                    <td className="px-3">{r.std}</td>
                    <td className="px-3">{r.min}</td>
                    <td className="px-3">{r.max}</td>
                    <td className={r.missing ? "px-3 text-warning" : "px-3"}>
                      {r.missing}
                      {typeof r.missingPercentage === "number" && r.missing > 0 ? ` (${r.missingPercentage}%)` : ""}
                    </td>
                    <td className={r.outliers ? "px-3 text-pink" : "px-3"}>{r.outliers ?? 0}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title={histChart?.title ?? activeDataset.charts.histogram?.title ?? "Value Distribution"} icon={BarChart2}>
          {histChart ? (
            <PlotlyChart figure={histChart.figure} height={290} exportName={histChart.title} showDownload />
          ) : (
            <HistogramChart data={activeDataset.charts.histogram?.data} height={280} />
          )}
        </Panel>
        <Panel title={scatterChart?.title ?? activeDataset.charts.scatter?.title ?? "Scatter Plot"} icon={ScatterIcon}>
          {scatterChart ? (
            <PlotlyChart figure={scatterChart.figure} height={290} exportName={scatterChart.title} showDownload />
          ) : (
            <ScatterPlot
              data={activeDataset.charts.scatter?.data}
              xLabel={activeDataset.charts.scatter?.xLabel}
              yLabel={activeDataset.charts.scatter?.yLabel}
              height={280}
            />
          )}
        </Panel>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title={boxChart?.title ?? "Box Plot & Outlier Spread"} icon={AlertTriangle}>
          {boxChart ? (
            <PlotlyChart figure={boxChart.figure} height={300} exportName={boxChart.title} showDownload />
          ) : (
            <EmptyState icon={AlertTriangle} title="No numeric columns available for box plot." compact />
          )}
        </Panel>
        <Panel title="Outlier Summary (IQR & Isolation Forest)" icon={AlertTriangle}>
          {outliers.length === 0 && !activeDataset.multivariateOutliers ? (
            <EmptyState icon={AlertTriangle} title="No statistical outliers detected." compact />
          ) : (
            <div className="space-y-2.5">
              {typeof activeDataset.multivariateOutliers === "number" && activeDataset.multivariateOutliers > 0 && (
                <div className="flex items-center justify-between rounded-xl border border-warning/30 bg-warning/10 px-3.5 py-2.5 text-sm">
                  <span>Multivariate Anomalies (Isolation Forest)</span>
                  <Pill tone="warning">{activeDataset.multivariateOutliers.toLocaleString()} rows</Pill>
                </div>
              )}
              {outliers.map((o) => (
                <div
                  key={o.column}
                  className="flex items-center justify-between gap-3 rounded-xl border border-border bg-secondary/40 px-3.5 py-2.5 text-sm"
                >
                  <div>
                    <p className="font-medium">{o.column}</p>
                    <p className="text-xs text-muted-foreground">
                      Expected IQR range: [{o.lowerBound}, {o.upperBound}]
                    </p>
                  </div>
                  <Pill tone="pink">
                    {o.outlierCount.toLocaleString()} ({o.percentage}%)
                  </Pill>
                </div>
              ))}
            </div>
          )}
        </Panel>
      </div>
      {missingChart && (
        <Panel title={missingChart.title} icon={AlertTriangle}>
          <PlotlyChart figure={missingChart.figure} height={280} exportName={missingChart.title} showDownload />
        </Panel>
      )}
      <Panel title="Correlation Heatmap" icon={Layers}>
        {heatmapChart ? (
          <PlotlyChart figure={heatmapChart.figure} height={340} exportName={heatmapChart.title} showDownload />
        ) : (
          <CorrelationHeatmap matrix={activeDataset.charts.correlation} />
        )}
      </Panel>
    </div>
  );
}
