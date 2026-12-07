import { createFileRoute } from "@tanstack/react-router";
import { BrainCircuit, Gauge, TrendingUp, TriangleAlert } from "lucide-react";
import { PageHeader, Panel, StatCard } from "@/components/app/ui";
import { InsightList } from "@/components/app/InsightList";
import { SalesTrendChart } from "@/components/app/charts";
import { insights } from "@/lib/mock-data";

export const Route = createFileRoute("/insights")({
  head: () => ({ meta: [
    { title: "AI Insights – AutoInsight AI" }, { name: "description", content: "Trends, highest and lowest values, unusual patterns and data quality notes." },
    { property: "og:title", content: "AI Insights – AutoInsight AI" }, { property: "og:description", content: "Trends, highest and lowest values, unusual patterns and data quality notes." },
    { property: "og:type", content: "website" }, { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: Insights,
});

function Insights() {
  return (
    <div className="space-y-6">
      <PageHeader title="AI Insights" subtitle="What our engine found in Sales_Data.xlsx" />
      <div className="relative overflow-hidden rounded-2xl bg-gradient-promo p-6 md:p-8">
        <BrainCircuit className="h-8 w-8 text-primary-glow" />
        <h2 className="mt-3 max-w-2xl text-xl font-semibold md:text-2xl">Sales grew 41% in Q4, led by laptops in Mumbai — but heavy discounts are eating into profit.</h2>
        <p className="mt-2 text-sm text-muted-foreground">Executive summary · generated from 10,000 rows and 12 columns</p>
      </div>
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard icon={TrendingUp} label="Trends found" value="8" tone="success" />
        <StatCard icon={TriangleAlert} label="Anomalies" value="3" tone="warning" />
        <StatCard icon={Gauge} label="Confidence" value="92%" tone="info" />
      </div>
      <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
        <Panel title="All Insights"><InsightList items={insights} detailed /></Panel>
        <Panel title="Trend behind the insights" icon={TrendingUp}><SalesTrendChart height={320} /></Panel>
      </div>
    </div>
  );
}
