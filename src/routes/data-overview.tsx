import { createFileRoute, Link } from "@tanstack/react-router";
import { AlertTriangle, CheckCircle2, Columns3, Copy, Download, FileSpreadsheet, Rows3, Table2, TrendingUp, Boxes, MapPin, Layers } from "lucide-react";
import { Panel, Pill, PrimaryButton, StatCard } from "@/components/app/ui";
import { CorrelationHeatmap, ProductBarChart, RegionDonut, SalesTrendChart } from "@/components/app/charts";
import { InsightList } from "@/components/app/InsightList";
import { ChatBox } from "@/components/app/ChatBox";
import { insights, inr, previewRows } from "@/lib/mock-data";

export const Route = createFileRoute("/data-overview")({
  head: () => ({ meta: [
    { title: "Data Overview – AutoInsight AI" }, { name: "description", content: "Preview of Sales_Data.xlsx with row counts, data quality and key charts." },
    { property: "og:title", content: "Data Overview – AutoInsight AI" }, { property: "og:description", content: "Preview of Sales_Data.xlsx with row counts, data quality and key charts." },
    { property: "og:type", content: "website" }, { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: DataOverview,
});

export function DatasetBar() {
  return (
    <div className="glass flex flex-col gap-4 p-4 sm:flex-row sm:items-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-success/15 text-success"><FileSpreadsheet className="h-6 w-6" /></span>
      <div className="flex-1"><p className="font-display font-semibold">Sales_Data.xlsx</p><p className="text-sm text-muted-foreground">Uploaded: Today, 10:24 AM</p></div>
      <Pill><CheckCircle2 className="h-3.5 w-3.5" />Analysis Completed</Pill>
      <Link to="/reports"><PrimaryButton><Download className="h-4 w-4" />Download Report</PrimaryButton></Link>
    </div>
  );
}

function DataOverview() {
  return (
    <div className="grid gap-6 xl:grid-cols-[1fr_340px]">
      <div className="min-w-0 space-y-6">
        <DatasetBar />
        <h1 className="text-2xl font-semibold md:text-3xl">Analysis Overview</h1>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard icon={Rows3} label="Total Rows" value="10,000" tone="info" />
          <StatCard icon={Columns3} label="Total Columns" value="12" tone="info" />
          <StatCard icon={AlertTriangle} label="Missing Values" value="120" sub="(1.2%)" tone="warning" />
          <StatCard icon={Copy} label="Duplicate Rows" value="32" sub="(0.32%)" tone="pink" />
        </div>
        <div className="grid gap-6 lg:grid-cols-2">
          <Panel title="Monthly Sales Trend" icon={TrendingUp}><SalesTrendChart /></Panel>
          <Panel title="Sales by Product" icon={Boxes}><ProductBarChart /></Panel>
          <Panel title="Sales by Region" icon={MapPin}><RegionDonut /></Panel>
          <Panel title="Correlation Heatmap" icon={Layers}><CorrelationHeatmap /></Panel>
        </div>
        <Panel title="Dataset Preview" icon={Table2} action={<span className="text-xs text-muted-foreground">First 8 of 10,000 rows</span>}>
          <div className="overflow-x-auto">
            <table className="w-full whitespace-nowrap text-sm">
              <thead className="text-left text-muted-foreground"><tr>{["Order ID","Date","Product","Region","Qty","Sales","Profit","Discount"].map((h) => <th key={h} className="px-3 pb-3 font-medium">{h}</th>)}</tr></thead>
              <tbody>{previewRows.map((r) => (
                <tr key={r.id} className="border-t border-border">
                  <td className="px-3 py-2.5 font-medium">{r.id}</td><td className="px-3">{r.date}</td><td className="px-3">{r.product}</td>
                  <td className="px-3">{r.region ?? <span className="text-warning">null</span>}</td><td className="px-3">{r.quantity}</td>
                  <td className="px-3">{inr(r.sales)}</td><td className="px-3">{r.profit === null ? <span className="text-warning">null</span> : inr(r.profit)}</td>
                  <td className="px-3">{Math.round(r.discount * 100)}%</td>
                </tr>))}</tbody>
            </table>
          </div>
        </Panel>
      </div>
      <div className="space-y-6">
        <Panel title="AI Insights"><InsightList items={insights.slice(0, 4)} /></Panel>
        <Panel title="Ask Your Data"><ChatBox compact /></Panel>
      </div>
    </div>
  );
}
