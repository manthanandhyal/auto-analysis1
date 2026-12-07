import { createFileRoute, Link } from "@tanstack/react-router";
import { AlertTriangle, Columns3, Database, FileSpreadsheet, Rows3, TrendingUp, BarChart3 } from "lucide-react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { PageHeader, Panel, Pill, StatCard, PrimaryButton } from "@/components/app/ui";
import { ProductBarChart, SalesTrendChart } from "@/components/app/charts";
import { InsightList } from "@/components/app/InsightList";
import { history, insights, weeklyActivity } from "@/lib/mock-data";

export const Route = createFileRoute("/")({
  head: () => ({ meta: [
    { title: "Overview – AutoInsight AI" }, { name: "description", content: "Your analytics workspace at a glance: datasets, rows processed and recent analyses." },
    { property: "og:title", content: "Overview – AutoInsight AI" }, { property: "og:description", content: "Your analytics workspace at a glance: datasets, rows processed and recent analyses." },
    { property: "og:type", content: "website" }, { name: "twitter:card", content: "summary_large_image" },
  ] }),
  component: Overview,
});

function Overview() {
  return (
    <div className="space-y-6">
      <PageHeader title="Welcome back, Divya" subtitle="Here's what's happening across your datasets." actions={<Link to="/upload"><PrimaryButton>New Analysis</PrimaryButton></Link>} />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard icon={Database} label="Datasets Analyzed" value="128" sub="+12 this week" />
        <StatCard icon={Rows3} label="Rows Processed" value="2.4M" tone="info" />
        <StatCard icon={Columns3} label="Total Columns" value="1,862" tone="cyan" />
        <StatCard icon={AlertTriangle} label="Missing Values Fixed" value="18,430" tone="warning" />
      </div>
      <div className="grid gap-6 xl:grid-cols-3">
        <Panel title="Monthly Sales Trend" icon={TrendingUp} className="xl:col-span-2"><SalesTrendChart height={260} /></Panel>
        <Panel title="Weekly Activity" icon={BarChart3}>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={weeklyActivity}><XAxis dataKey="day" stroke="var(--muted-foreground)" fontSize={12} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={{ background: "var(--popover)", border: "1px solid var(--border)", borderRadius: 12 }} cursor={{ fill: "oklch(1 0 0 / 4%)" }} />
              <Bar dataKey="datasets" fill="var(--chart-1)" radius={[6, 6, 0, 0]} /><Bar dataKey="rows" fill="var(--chart-3)" radius={[6, 6, 0, 0]} /></BarChart>
          </ResponsiveContainer>
        </Panel>
      </div>
      <div className="grid gap-6 xl:grid-cols-3">
        <Panel title="Recent Analysis History" icon={FileSpreadsheet} className="xl:col-span-2">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-muted-foreground"><tr><th className="pb-3 font-medium">Dataset</th><th className="pb-3 font-medium">Rows</th><th className="pb-3 font-medium">Columns</th><th className="pb-3 font-medium">Date</th><th className="pb-3 font-medium">Status</th></tr></thead>
              <tbody>{history.map((h) => (
                <tr key={h.name} className="border-t border-border">
                  <td className="py-3"><Link to="/data-overview" className="flex items-center gap-2 font-medium hover:text-primary-glow"><FileSpreadsheet className="h-4 w-4 text-success" />{h.name}</Link></td>
                  <td>{h.rows.toLocaleString()}</td><td>{h.cols}</td><td className="text-muted-foreground">{h.date}</td>
                  <td><Pill tone={h.status === "Completed" ? "success" : "info"}>{h.status}</Pill></td>
                </tr>))}</tbody>
            </table>
          </div>
        </Panel>
        <Panel title="Latest AI Insights" action={<Link to="/insights" className="text-xs text-primary-glow hover:underline">View all</Link>}><InsightList items={insights.slice(0, 3)} /></Panel>
      </div>
      <Panel title="Sales by Product"><ProductBarChart /></Panel>
    </div>
  );
}
