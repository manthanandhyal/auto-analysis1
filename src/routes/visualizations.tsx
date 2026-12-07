import { createFileRoute } from "@tanstack/react-router";
import { BarChart2, Boxes, Layers, LineChart, MapPin, ScatterChart as ScatterIcon } from "lucide-react";
import { PageHeader, Panel } from "@/components/app/ui";
import { CorrelationHeatmap, HistogramChart, ProductBarChart, RegionDonut, SalesProfitLine, ScatterPlot } from "@/components/app/charts";

export const Route = createFileRoute("/visualizations")({
  head: () => ({ meta: [
    { title: "Visualizations – AutoInsight AI" }, { name: "description", content: "Automatically generated bar, line, pie, histogram, scatter and heatmap charts." },
    { property: "og:title", content: "Visualizations – AutoInsight AI" }, { property: "og:description", content: "Automatically generated bar, line, pie, histogram, scatter and heatmap charts." },
    { property: "og:type", content: "website" }, { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: Viz,
});

function Viz() {
  return (
    <div className="space-y-6">
      <PageHeader title="Visualizations" subtitle="Six charts generated automatically from your dataset" />
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Bar · Sales by Product" icon={Boxes}><ProductBarChart height={260} /></Panel>
        <Panel title="Line · Sales vs Profit" icon={LineChart}><SalesProfitLine height={260} /></Panel>
        <Panel title="Pie · Sales by Region" icon={MapPin}><RegionDonut /></Panel>
        <Panel title="Histogram · Order Value" icon={BarChart2}><HistogramChart height={260} /></Panel>
        <Panel title="Scatter · Quantity vs Sales" icon={ScatterIcon}><ScatterPlot height={260} /></Panel>
        <Panel title="Correlation Heatmap" icon={Layers}><CorrelationHeatmap /></Panel>
      </div>
    </div>
  );
}
