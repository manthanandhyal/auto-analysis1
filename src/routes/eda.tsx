import { createFileRoute } from "@tanstack/react-router";
import { BarChart2, Layers, ScatterChart as ScatterIcon, Sigma } from "lucide-react";
import { PageHeader, Panel } from "@/components/app/ui";
import { CorrelationHeatmap, HistogramChart, ScatterPlot } from "@/components/app/charts";
import { statsSummary } from "@/lib/mock-data";

export const Route = createFileRoute("/eda")({
  head: () => ({ meta: [
    { title: "EDA & Statistics – AutoInsight AI" }, { name: "description", content: "Statistical summary, distributions and correlations for every column." },
    { property: "og:title", content: "EDA & Statistics – AutoInsight AI" }, { property: "og:description", content: "Statistical summary, distributions and correlations for every column." },
    { property: "og:type", content: "website" }, { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: Eda,
});

function Eda() {
  return (
    <div className="space-y-6">
      <PageHeader title="EDA & Statistics" subtitle="Descriptive statistics for Sales_Data.xlsx" />
      <Panel title="Statistical Summary" icon={Sigma}>
        <div className="overflow-x-auto">
          <table className="w-full whitespace-nowrap text-sm">
            <thead className="text-left text-muted-foreground"><tr>{["Column","Type","Mean","Median","Std Dev","Min","Max","Missing"].map((h) => <th key={h} className="px-3 pb-3 font-medium">{h}</th>)}</tr></thead>
            <tbody>{statsSummary.map((r) => (
              <tr key={r.column} className="border-t border-border">
                <td className="px-3 py-3 font-medium">{r.column}</td><td className="px-3 text-muted-foreground">{r.type}</td><td className="px-3">{r.mean}</td><td className="px-3">{r.median}</td>
                <td className="px-3">{r.std}</td><td className="px-3">{r.min}</td><td className="px-3">{r.max}</td><td className={r.missing ? "px-3 text-warning" : "px-3"}>{r.missing}</td>
              </tr>))}</tbody>
          </table>
        </div>
      </Panel>
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Sales Distribution (Histogram)" icon={BarChart2}><HistogramChart height={280} /></Panel>
        <Panel title="Quantity vs Sales" icon={ScatterIcon}><ScatterPlot height={280} /></Panel>
      </div>
      <Panel title="Correlation Heatmap" icon={Layers}><CorrelationHeatmap /></Panel>
    </div>
  );
}
