import { BarChart3 } from "lucide-react";
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer,
  Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis,
} from "recharts";
import type {
  CategoryPoint,
  CorrelationMatrix,
  HistogramBin,
  ScatterPoint,
  TrendPoint,
} from "@/lib/dataset-types";
import { EmptyState } from "./ui";

const C = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-4)", "var(--chart-5)"];
const axis = { stroke: "var(--muted-foreground)", fontSize: 12, tickLine: false, axisLine: false } as const;
const tip = {
  contentStyle: {
    background: "var(--popover)",
    border: "1px solid var(--border)",
    borderRadius: 12,
    color: "var(--foreground)",
  },
  cursor: { fill: "oklch(1 0 0 / 4%)" },
};

const formatCompact = (v: number) => {
  if (Math.abs(v) >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`;
  if (Math.abs(v) >= 1_000) return `${(v / 1_000).toFixed(1)}k`;
  return String(v);
};

function ChartEmpty({ message = "Charts will appear after dataset analysis." }: { message?: string }) {
  return <EmptyState icon={BarChart3} title={message} compact />;
}

export function TrendAreaChart({
  data,
  height = 240,
  valueLabel = "Value",
}: {
  data?: TrendPoint[] | undefined;
  height?: number | undefined;
  valueLabel?: string | undefined;
}) {
  if (!data || data.length === 0) return <ChartEmpty />;

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ left: -10, right: 8, top: 8 }}>
        <defs>
          <linearGradient id="g1" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--chart-1)" stopOpacity={0.45} />
            <stop offset="100%" stopColor="var(--chart-1)" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="label" {...axis} />
        <YAxis {...axis} tickFormatter={formatCompact} />
        <Tooltip {...tip} formatter={(v: number) => [v.toLocaleString(), valueLabel]} />
        <Area
          type="monotone"
          dataKey="value"
          stroke="var(--chart-1)"
          strokeWidth={2.5}
          fill="url(#g1)"
          dot={{ r: 3, fill: "var(--chart-1)" }}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function ComparisonLineChart({
  data,
  height = 240,
  primaryLabel = "Primary",
  secondaryLabel = "Secondary",
}: {
  data?: TrendPoint[] | undefined;
  height?: number | undefined;
  primaryLabel?: string | undefined;
  secondaryLabel?: string | undefined;
}) {
  if (!data || data.length === 0) return <ChartEmpty />;

  const hasSecondary = data.some((d) => typeof d.secondaryValue === "number");

  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ left: -10, right: 8, top: 8 }}>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="label" {...axis} />
        <YAxis {...axis} tickFormatter={formatCompact} />
        <Tooltip {...tip} />
        <Line type="monotone" dataKey="value" name={primaryLabel} stroke="var(--chart-1)" strokeWidth={2.5} dot={false} />
        {hasSecondary && (
          <Line type="monotone" dataKey="secondaryValue" name={secondaryLabel} stroke="var(--chart-3)" strokeWidth={2.5} dot={false} />
        )}
      </LineChart>
    </ResponsiveContainer>
  );
}

export function CategoryBarChart({
  data,
  height = 240,
}: {
  data?: CategoryPoint[] | undefined;
  height?: number | undefined;
}) {
  if (!data || data.length === 0) return <ChartEmpty />;

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ left: -10, right: 8, top: 8 }}>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="name" {...axis} />
        <YAxis {...axis} tickFormatter={formatCompact} />
        <Tooltip {...tip} formatter={(v: number) => v.toLocaleString()} />
        <Bar dataKey="value" radius={[8, 8, 0, 0]}>
          {data.map((_, i) => (
            <Cell key={i} fill={C[i % C.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

export function DistributionDonutChart({
  data,
  totalLabel,
}: {
  data?: CategoryPoint[] | undefined;
  totalLabel?: string | undefined;
}) {
  if (!data || data.length === 0) return <ChartEmpty />;

  const total = data.reduce((sum, item) => sum + item.value, 0);

  return (
    <div className="flex flex-col items-center gap-6 sm:flex-row">
      <div className="relative h-52 w-52 shrink-0">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie data={data} dataKey="value" innerRadius={62} outerRadius={96} stroke="none" paddingAngle={2}>
              {data.map((_, i) => (
                <Cell key={i} fill={C[i % C.length]} />
              ))}
            </Pie>
            <Tooltip {...tip} formatter={(v: number) => v.toLocaleString()} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xs text-muted-foreground">Total</span>
          <span className="font-display text-lg font-semibold">{totalLabel ?? total.toLocaleString()}</span>
        </div>
      </div>
      <ul className="space-y-2.5 whitespace-nowrap text-sm">
        {data.map((r, i) => (
          <li key={r.name} className="flex items-center gap-2.5">
            <span className="h-3 w-3 rounded-full" style={{ background: C[i % C.length] }} />
            {r.name} – {r.value.toLocaleString()}
          </li>
        ))}
      </ul>
    </div>
  );
}

export function HistogramChart({
  data,
  height = 240,
}: {
  data?: HistogramBin[] | undefined;
  height?: number | undefined;
}) {
  if (!data || data.length === 0) return <ChartEmpty />;

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} barCategoryGap={2} margin={{ left: -10, right: 8, top: 8 }}>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="range" {...axis} />
        <YAxis {...axis} />
        <Tooltip {...tip} />
        <Bar dataKey="count" fill="var(--chart-2)" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function ScatterPlot({
  data,
  xLabel = "X",
  yLabel = "Y",
  height = 240,
}: {
  data?: ScatterPoint[] | undefined;
  xLabel?: string | undefined;
  yLabel?: string | undefined;
  height?: number | undefined;
}) {
  if (!data || data.length === 0) return <ChartEmpty />;

  return (
    <ResponsiveContainer width="100%" height={height}>
      <ScatterChart margin={{ left: -10, right: 8, top: 8 }}>
        <CartesianGrid stroke="var(--border)" />
        <XAxis dataKey="x" name={xLabel} type="number" {...axis} />
        <YAxis dataKey="y" name={yLabel} type="number" {...axis} tickFormatter={formatCompact} />
        <ZAxis range={[40, 40]} />
        <Tooltip {...tip} />
        <Scatter data={data} fill="var(--chart-3)" fillOpacity={0.8} />
      </ScatterChart>
    </ResponsiveContainer>
  );
}

function cellColor(v: number) {
  if (v >= 0) return `color-mix(in oklab, var(--chart-1) ${Math.round(25 + v * 75)}%, var(--background))`;
  return `color-mix(in oklab, var(--chart-2) ${Math.round(25 + -v * 75)}%, var(--background))`;
}

export function CorrelationHeatmap({ matrix }: { matrix?: CorrelationMatrix | undefined }) {
  if (!matrix || matrix.labels.length === 0 || matrix.values.length === 0) {
    return <ChartEmpty />;
  }

  return (
    <div className="overflow-x-auto">
      <table className="mx-auto border-separate border-spacing-1 text-sm">
        <tbody>
          {matrix.values.map((row, i) => (
            <tr key={matrix.labels[i] ?? i}>
              <th className="pr-2 text-right font-medium text-muted-foreground">{matrix.labels[i]}</th>
              {row.map((v, j) => (
                <td key={j} className="h-11 w-16 rounded-md text-center font-semibold" style={{ background: cellColor(v) }}>
                  {v.toFixed(2)}
                </td>
              ))}
            </tr>
          ))}
          <tr>
            <th />
            {matrix.labels.map((l) => (
              <th key={l} className="pt-1 font-medium text-muted-foreground">{l}</th>
            ))}
          </tr>
        </tbody>
      </table>
    </div>
  );
}
