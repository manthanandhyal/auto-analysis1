import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer,
  Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis,
} from "recharts";
import { corrLabels, correlation, histogram, inr, monthlySales, salesByProduct, salesByRegion, scatter } from "@/lib/mock-data";

const C = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-4)", "var(--chart-5)"];
const axis = { stroke: "var(--muted-foreground)", fontSize: 12, tickLine: false, axisLine: false } as const;
const tip = { contentStyle: { background: "var(--popover)", border: "1px solid var(--border)", borderRadius: 12, color: "var(--foreground)" }, cursor: { fill: "oklch(1 0 0 / 4%)" } };
const k = (v: number) => (v >= 1000 ? `₹${v / 1000}k` : `₹${v}`);

export function SalesTrendChart({ height = 240 }: { height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={monthlySales} margin={{ left: -10, right: 8, top: 8 }}>
        <defs><linearGradient id="g1" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="var(--chart-1)" stopOpacity={0.45} /><stop offset="100%" stopColor="var(--chart-1)" stopOpacity={0} /></linearGradient></defs>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="month" {...axis} /><YAxis {...axis} tickFormatter={k} />
        <Tooltip {...tip} formatter={(v: number) => inr(v)} />
        <Area type="monotone" dataKey="sales" stroke="var(--chart-1)" strokeWidth={2.5} fill="url(#g1)" dot={{ r: 3, fill: "var(--chart-1)" }} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function SalesProfitLine({ height = 240 }: { height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={monthlySales} margin={{ left: -10, right: 8, top: 8 }}>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="month" {...axis} /><YAxis {...axis} tickFormatter={k} />
        <Tooltip {...tip} formatter={(v: number) => inr(v)} />
        <Line type="monotone" dataKey="sales" stroke="var(--chart-1)" strokeWidth={2.5} dot={false} />
        <Line type="monotone" dataKey="profit" stroke="var(--chart-3)" strokeWidth={2.5} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function ProductBarChart({ height = 240 }: { height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={salesByProduct} margin={{ left: -10, right: 8, top: 8 }}>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="name" {...axis} /><YAxis {...axis} tickFormatter={k} />
        <Tooltip {...tip} formatter={(v: number) => inr(v)} />
        <Bar dataKey="value" radius={[8, 8, 0, 0]}>{salesByProduct.map((_, i) => <Cell key={i} fill={C[i]} />)}</Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

export function RegionDonut() {
  return (
    <div className="flex flex-col items-center gap-6 sm:flex-row">
      <div className="relative h-52 w-52 shrink-0">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart><Pie data={salesByRegion} dataKey="value" innerRadius={62} outerRadius={96} stroke="none" paddingAngle={2}>
            {salesByRegion.map((_, i) => <Cell key={i} fill={C[i]} />)}</Pie><Tooltip {...tip} formatter={(v: number) => `${v}%`} /></PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xs text-muted-foreground">Total</span><span className="font-display text-lg font-semibold">₹5,80,000</span>
        </div>
      </div>
      <ul className="space-y-2.5 whitespace-nowrap text-sm">
        {salesByRegion.map((r, i) => <li key={r.name} className="flex items-center gap-2.5"><span className="h-3 w-3 rounded-full" style={{ background: C[i] }} />{r.name} – {r.value}%</li>)}
      </ul>
    </div>
  );
}

export function HistogramChart({ height = 240 }: { height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={histogram} barCategoryGap={2} margin={{ left: -10, right: 8, top: 8 }}>
        <CartesianGrid stroke="var(--border)" vertical={false} />
        <XAxis dataKey="range" {...axis} /><YAxis {...axis} />
        <Tooltip {...tip} />
        <Bar dataKey="count" fill="var(--chart-2)" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function ScatterPlot({ height = 240 }: { height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ScatterChart margin={{ left: -10, right: 8, top: 8 }}>
        <CartesianGrid stroke="var(--border)" />
        <XAxis dataKey="quantity" name="Quantity" type="number" {...axis} />
        <YAxis dataKey="sales" name="Sales" type="number" {...axis} tickFormatter={k} />
        <ZAxis range={[40, 40]} />
        <Tooltip {...tip} />
        <Scatter data={scatter} fill="var(--chart-3)" fillOpacity={0.8} />
      </ScatterChart>
    </ResponsiveContainer>
  );
}

function cellColor(v: number) {
  if (v >= 0) return `color-mix(in oklab, var(--chart-1) ${Math.round(25 + v * 75)}%, var(--background))`;
  return `color-mix(in oklab, var(--chart-2) ${Math.round(25 + -v * 75)}%, var(--background))`;
}

export function CorrelationHeatmap() {
  return (
    <div className="overflow-x-auto">
      <table className="mx-auto border-separate border-spacing-1 text-sm">
        <tbody>
          {correlation.map((row, i) => (
            <tr key={i}>
              <th className="pr-2 text-right font-medium text-muted-foreground">{corrLabels[i]}</th>
              {row.map((v, j) => <td key={j} className="h-11 w-16 rounded-md text-center font-semibold" style={{ background: cellColor(v) }}>{v.toFixed(2)}</td>)}
            </tr>
          ))}
          <tr><th />{corrLabels.map((l) => <th key={l} className="pt-1 font-medium text-muted-foreground">{l}</th>)}</tr>
        </tbody>
      </table>
    </div>
  );
}
