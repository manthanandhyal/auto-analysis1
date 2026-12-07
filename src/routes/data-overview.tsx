import { createFileRoute, Link } from "@tanstack/react-router";
import {
  AlertTriangle,
  Boxes,
  Calendar,
  CheckCircle2,
  Columns3,
  Copy,
  Database,
  Download,
  FileSpreadsheet,
  Layers,
  Loader2,
  MapPin,
  Rows3,
  Table2,
  Tags,
  TrendingUp,
} from "lucide-react";
import { toast } from "sonner";
import { CategoryBarChart, CorrelationHeatmap, DistributionDonutChart, TrendAreaChart } from "@/components/app/charts";
import { ChatBox } from "@/components/app/ChatBox";
import { InsightList } from "@/components/app/InsightList";
import { PlotlyChart } from "@/components/app/PlotlyChart";
import { EmptyState, ErrorState, LoadingState, PageHeader, Panel, Pill, PrimaryButton, StatCard } from "@/components/app/ui";
import { useDataset } from "@/lib/dataset-context";

export const Route = createFileRoute("/data-overview")({
  head: () => ({
    meta: [
      { title: "Data Overview – AutoInsight AI" },
      { name: "description", content: "Inspect uploaded dataset summary, row counts, data quality and preview." },
      { property: "og:title", content: "Data Overview – AutoInsight AI" },
      { property: "og:description", content: "Inspect uploaded dataset summary, row counts, data quality and preview." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: DataOverview,
});

export function DatasetBar() {
  const { activeDataset, pendingFile, analyzeFile, isLoading, isGeneratingPdf, generatePdfReport } = useDataset();
  if (!activeDataset) return null;

  const sheets = activeDataset.sheetNames ?? [];

  const handleDownloadPdf = async () => {
    const report = await generatePdfReport(activeDataset.id);
    if (report) {
      toast.success(`Generated and downloaded ${report.fileName ?? "PDF report"}`);
    } else {
      toast.error("Failed to generate PDF report.");
    }
  };

  return (
    <div className="glass flex flex-col gap-4 p-4 sm:flex-row sm:items-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-success/15 text-success">
        <FileSpreadsheet className="h-6 w-6" />
      </span>
      <div className="flex-1">
        <p className="font-display font-semibold">{activeDataset.name}</p>
        <p className="text-sm text-muted-foreground">
          Uploaded: {activeDataset.uploadedAt}
          {activeDataset.sheetName ? ` · Sheet: ${activeDataset.sheetName}` : ""}
        </p>
      </div>
      {sheets.length > 1 && pendingFile && (
        <select
          aria-label="Select worksheet"
          disabled={isLoading}
          value={activeDataset.sheetName ?? sheets[0]}
          onChange={(e) => void analyzeFile(pendingFile, e.target.value)}
          className="rounded-xl border border-input bg-background/60 px-3 py-2 text-sm outline-none focus:border-primary"
        >
          {sheets.map((sheet) => (
            <option key={sheet} value={sheet}>
              {sheet}
            </option>
          ))}
        </select>
      )}
      <Pill tone={activeDataset.status === "Completed" ? "success" : activeDataset.status === "Failed" ? "pink" : "info"}>
        <CheckCircle2 className="h-3.5 w-3.5" />
        {activeDataset.status === "Completed" ? "Analysis Completed" : activeDataset.status}
      </Pill>
      <PrimaryButton disabled={isGeneratingPdf} onClick={() => void handleDownloadPdf()}>
        {isGeneratingPdf ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
        {isGeneratingPdf ? "Generating PDF…" : "Download PDF Report"}
      </PrimaryButton>
    </div>
  );
}

function DataOverview() {
  const { activeDataset, isLoading, error } = useDataset();

  if (isLoading) {
    return (
      <div className="space-y-6">
        <PageHeader title="Data Overview" subtitle="Inspecting dataset structure and quality..." />
        <Panel title="Loading Dataset">
          <LoadingState message="Generating dataset overview..." />
        </Panel>
      </div>
    );
  }

  if (error && !activeDataset) {
    return (
      <div className="space-y-6">
        <PageHeader title="Data Overview" />
        <Panel title="Unable to load dataset">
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
          title="Data Overview"
          subtitle="Upload a dataset to inspect row counts, missing values, charts, and sample rows."
          actions={
            <Link to="/upload">
              <PrimaryButton>Upload Dataset</PrimaryButton>
            </Link>
          }
        />
        <Panel title="Dataset Summary" icon={Database}>
          <EmptyState
            icon={FileSpreadsheet}
            title="No dataset uploaded yet."
            description="Upload a CSV or Excel file to inspect its schema, quality metrics, and data preview."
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

  const totalCells = activeDataset.rowCount * activeDataset.columnCount;
  const missingPct =
    activeDataset.missingPercentage !== undefined
      ? activeDataset.missingPercentage.toFixed(1)
      : totalCells > 0
        ? ((activeDataset.missingCount / totalCells) * 100).toFixed(1)
        : "0";
  const duplicatePct =
    activeDataset.duplicatePercentage !== undefined
      ? activeDataset.duplicatePercentage.toFixed(2)
      : activeDataset.rowCount > 0
        ? ((activeDataset.duplicateCount / activeDataset.rowCount) * 100).toFixed(2)
        : "0";
  const categoricalSummaries = activeDataset.categoricalSummaries ?? [];
  const dateColumns = activeDataset.dateColumns ?? [];
  const plotlyCharts = activeDataset.plotlyCharts ?? [];

  return (
    <div className="grid gap-6 xl:grid-cols-[1fr_340px]">
      <div className="min-w-0 space-y-6">
        <DatasetBar />
        <h1 className="text-2xl font-semibold md:text-3xl">Analysis Overview</h1>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard icon={Rows3} label="Total Rows" value={activeDataset.rowCount.toLocaleString()} tone="info" />
          <StatCard icon={Columns3} label="Total Columns" value={activeDataset.columnCount.toLocaleString()} tone="info" />
          <StatCard
            icon={AlertTriangle}
            label="Missing Values"
            value={activeDataset.missingCount.toLocaleString()}
            sub={`(${missingPct}%)`}
            tone="warning"
          />
          <StatCard
            icon={Copy}
            label="Duplicate Rows"
            value={activeDataset.duplicateCount.toLocaleString()}
            sub={`(${duplicatePct}%)`}
            tone="pink"
          />
        </div>
        {plotlyCharts.length > 0 ? (
          <div className="grid gap-6 lg:grid-cols-2">
            {plotlyCharts.slice(0, 4).map((ch) => (
              <Panel key={ch.id} title={ch.title} icon={TrendingUp}>
                <PlotlyChart figure={ch.figure} height={260} exportName={ch.title} showDownload />
              </Panel>
            ))}
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-2">
            <Panel title={activeDataset.charts.trend?.title ?? "Trend Overview"} icon={TrendingUp}>
              <TrendAreaChart
                data={activeDataset.charts.trend?.data}
                valueLabel={activeDataset.charts.trend?.primaryLabel}
              />
            </Panel>
            <Panel title={activeDataset.charts.categoryBreakdown?.title ?? "Category Breakdown"} icon={Boxes}>
              <CategoryBarChart data={activeDataset.charts.categoryBreakdown?.data} />
            </Panel>
            <Panel title={activeDataset.charts.distributionShare?.title ?? "Distribution Share"} icon={MapPin}>
              <DistributionDonutChart
                data={activeDataset.charts.distributionShare?.data}
                totalLabel={activeDataset.charts.distributionShare?.totalLabel}
              />
            </Panel>
            <Panel title="Correlation Heatmap" icon={Layers}>
              <CorrelationHeatmap matrix={activeDataset.charts.correlation} />
            </Panel>
          </div>
        )}
        <Panel
          title="Dataset Preview"
          icon={Table2}
          action={
            activeDataset.previewRows.length > 0 ? (
              <span className="text-xs text-muted-foreground">
                First {activeDataset.previewRows.length} of {activeDataset.rowCount.toLocaleString()} rows
              </span>
            ) : undefined
          }
        >
          {activeDataset.previewRows.length === 0 || activeDataset.columns.length === 0 ? (
            <EmptyState icon={Table2} title="No preview rows available." compact />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full whitespace-nowrap text-sm">
                <thead className="text-left text-muted-foreground">
                  <tr>
                    {activeDataset.columns.map((col) => (
                      <th key={col} className="px-3 pb-3 font-medium">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {activeDataset.previewRows.map((row, idx) => (
                    <tr key={idx} className="border-t border-border">
                      {activeDataset.columns.map((col) => {
                        const val = row[col];
                        return (
                          <td key={col} className="px-3 py-2.5">
                            {val === null || val === undefined || val === "" ? (
                              <span className="text-warning">null</span>
                            ) : (
                              String(val)
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
        <div className="grid gap-6 lg:grid-cols-2">
          <Panel title="Column Types & Date Detection" icon={Calendar}>
            <div className="space-y-3">
              <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                <span>Detected Date Columns:</span>
                {dateColumns.length > 0 ? (
                  dateColumns.map((col) => (
                    <Pill key={col} tone="cyan">
                      {col}
                    </Pill>
                  ))
                ) : (
                  <span>None detected</span>
                )}
              </div>
              <div className="flex flex-wrap gap-2">
                {activeDataset.columns.map((col) => (
                  <span
                    key={col}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-secondary/40 px-2.5 py-1 text-xs"
                  >
                    <span className="font-medium">{col}</span>
                    <span className="text-muted-foreground">
                      · {activeDataset.columnTypes?.[col] ?? "Unknown"}
                    </span>
                  </span>
                ))}
              </div>
            </div>
          </Panel>
          <Panel title="Categorical Summaries" icon={Tags}>
            {categoricalSummaries.length === 0 ? (
              <EmptyState icon={Tags} title="No categorical columns detected." compact />
            ) : (
              <ul className="space-y-2.5 text-sm">
                {categoricalSummaries.slice(0, 6).map((cat) => (
                  <li
                    key={cat.column}
                    className="flex items-center justify-between gap-3 rounded-xl border border-border bg-secondary/40 px-3.5 py-2.5"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-medium">{cat.column}</p>
                      <p className="truncate text-xs text-muted-foreground">
                        Top: {cat.topValue ?? "—"} ({cat.topCount.toLocaleString()})
                      </p>
                    </div>
                    <Pill tone="info">{cat.uniqueCount.toLocaleString()} unique</Pill>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        </div>
      </div>
      <div className="space-y-6">
        <Panel title="AI Insights">
          <InsightList items={activeDataset.insights.slice(0, 4)} />
        </Panel>
        <Panel title="Ask Your Data">
          <ChatBox compact />
        </Panel>
      </div>
    </div>
  );
}
