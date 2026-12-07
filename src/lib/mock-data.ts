export const monthlySales = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"].map((m, i) => ({
  month: m,
  sales: [22000, 40000, 29000, 21000, 51000, 48000, 56000, 67000, 55000, 72000, 80000, 95000][i]!,
  profit: [6000, 11000, 8000, 5000, 15000, 13000, 17000, 20000, 16000, 22000, 25000, 31000][i]!,
}));

export const salesByProduct = [
  { name: "Laptop", value: 180000 },
  { name: "Mobile", value: 98000 },
  { name: "Tablet", value: 72000 },
  { name: "Accessory", value: 45000 },
];

export const salesByRegion = [
  { name: "Mumbai", value: 34 },
  { name: "Pune", value: 26 },
  { name: "Nagpur", value: 20 },
  { name: "Delhi", value: 12 },
  { name: "Other", value: 8 },
];

export const histogram = [
  { range: "0-5k", count: 820 }, { range: "5-10k", count: 1640 }, { range: "10-15k", count: 2410 },
  { range: "15-20k", count: 2180 }, { range: "20-25k", count: 1460 }, { range: "25-30k", count: 890 },
  { range: "30-35k", count: 400 }, { range: "35k+", count: 200 },
];

export const scatter = Array.from({ length: 60 }, (_, i) => {
  const q = 5 + ((i * 37) % 95);
  return { quantity: q, sales: Math.round(q * 820 + ((i * 7919) % 18000) - 6000) };
});

export const corrLabels = ["Sales", "Profit", "Discount", "Quantity"];
export const correlation = [
  [1, 0.92, -0.36, 0.81],
  [0.92, 1, -0.4, 0.78],
  [-0.36, -0.4, 1, -0.28],
  [0.81, 0.78, -0.28, 1],
];

export const previewRows = [
  { id: "ORD-1001", date: "2026-01-04", product: "Laptop", region: "Mumbai", quantity: 3, sales: 186000, profit: 41200, discount: 0.05 },
  { id: "ORD-1002", date: "2026-01-05", product: "Mobile", region: "Pune", quantity: 5, sales: 74500, profit: 15100, discount: 0.1 },
  { id: "ORD-1003", date: "2026-01-06", product: "Tablet", region: "Nagpur", quantity: 2, sales: 41800, profit: null, discount: 0.0 },
  { id: "ORD-1004", date: "2026-01-06", product: "Accessory", region: "Delhi", quantity: 12, sales: 14400, profit: 3900, discount: 0.15 },
  { id: "ORD-1005", date: "2026-01-07", product: "Laptop", region: "Mumbai", quantity: 1, sales: 64000, profit: 13800, discount: 0.0 },
  { id: "ORD-1006", date: "2026-01-08", product: "Mobile", region: null, quantity: 4, sales: 58900, profit: 11700, discount: 0.08 },
  { id: "ORD-1007", date: "2026-01-09", product: "Tablet", region: "Pune", quantity: 3, sales: 62100, profit: 12300, discount: 0.05 },
  { id: "ORD-1008", date: "2026-01-10", product: "Accessory", region: "Mumbai", quantity: 20, sales: 23800, profit: 7400, discount: 0.2 },
];

export const statsSummary = [
  { column: "Sales", type: "Numeric", mean: "18,452", median: "15,900", std: "9,214", min: "450", max: "1,86,000", missing: 0 },
  { column: "Profit", type: "Numeric", mean: "4,108", median: "3,520", std: "2,876", min: "-1,200", max: "41,200", missing: 48 },
  { column: "Quantity", type: "Numeric", mean: "4.7", median: "3", std: "3.9", min: "1", max: "40", missing: 0 },
  { column: "Discount", type: "Numeric", mean: "0.08", median: "0.05", std: "0.06", min: "0.00", max: "0.40", missing: 12 },
  { column: "Region", type: "Category", mean: "—", median: "—", std: "—", min: "—", max: "—", missing: 60 },
];

export const missingByColumn = [
  { column: "Region", missing: 60 }, { column: "Profit", missing: 48 },
  { column: "Discount", missing: 12 }, { column: "Customer", missing: 0 }, { column: "Sales", missing: 0 },
];

export const history = [
  { name: "Sales_Data.xlsx", rows: 10000, cols: 12, date: "Today, 10:24 AM", status: "Completed" },
  { name: "Customer_Churn.csv", rows: 7043, cols: 21, date: "Yesterday, 4:12 PM", status: "Completed" },
  { name: "Inventory_Q3.xls", rows: 3280, cols: 9, date: "Dec 3, 2026", status: "Completed" },
  { name: "Marketing_Spend.csv", rows: 1540, cols: 14, date: "Nov 28, 2026", status: "Completed" },
  { name: "HR_Attrition.xlsx", rows: 1470, cols: 35, date: "Nov 21, 2026", status: "Archived" },
];

export const weeklyActivity = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"].map((d, i) => ({
  day: d, datasets: [4, 7, 5, 9, 11, 3, 6][i]!, rows: [12, 21, 15, 30, 38, 8, 17][i]!,
}));

export type Insight = { kind: "up" | "down" | "star" | "alert" | "people"; title: string; detail: string; category: string };
export const insights: Insight[] = [
  { kind: "up", category: "Trend", title: "Highest sales were recorded in December (₹95,000).", detail: "Q4 grew 41% versus Q3, driven by festive-season laptop demand." },
  { kind: "star", category: "Top performer", title: "Laptop generated the highest revenue (₹1,80,000).", detail: "Laptops make up 31% of total sales with only 18% of orders." },
  { kind: "down", category: "Lowest value", title: "Sales in April were 28% lower than March.", detail: "The dip coincides with a 0% discount period across all regions." },
  { kind: "people", category: "Segment", title: "Mumbai contributed 34% of total sales.", detail: "Mumbai and Pune together account for 60% of revenue." },
  { kind: "alert", category: "Unusual pattern", title: "Discounts above 20% reduce profit sharply.", detail: "Orders with >20% discount show a 3.2× higher chance of negative profit." },
  { kind: "alert", category: "Data quality", title: "Region column has 60 missing values (0.6%).", detail: "32 duplicate rows were detected — mostly repeated ORD IDs on Jan 8." },
];

export const suggestedQuestions = [
  "Which product has the highest sales?",
  "What was the worst month?",
  "Which region is growing fastest?",
  "Are discounts hurting profit?",
];

export const sampleAnswers: Record<string, string> = {
  "Which product has the highest sales?": "**Laptop** has the highest total sales of **₹1,80,000**, which is 31% of overall sales. Mobile follows at ₹98,000.",
  "What was the worst month?": "**April** was the weakest month at **₹21,000** — 28% lower than March. No discounts were running that month.",
  "Which region is growing fastest?": "**Pune** grew fastest, up **18%** quarter-over-quarter, while Mumbai remains the largest region at 34% share.",
  "Are discounts hurting profit?": "Yes, above a point. Discount and profit have a correlation of **-0.40**. Orders with more than 20% discount are 3.2× more likely to lose money.",
};

export const reports = [
  { title: "Annual Sales Performance", dataset: "Sales_Data.xlsx", date: "Dec 7, 2026", pages: 14, size: "2.4 MB" },
  { title: "Customer Churn Drivers", dataset: "Customer_Churn.csv", date: "Dec 6, 2026", pages: 9, size: "1.8 MB" },
  { title: "Q3 Inventory Health", dataset: "Inventory_Q3.xls", date: "Dec 3, 2026", pages: 7, size: "1.1 MB" },
  { title: "Marketing ROI Review", dataset: "Marketing_Spend.csv", date: "Nov 28, 2026", pages: 11, size: "2.0 MB" },
  { title: "Attrition Risk Analysis", dataset: "HR_Attrition.xlsx", date: "Nov 21, 2026", pages: 12, size: "2.2 MB" },
];

export const inr = (n: number) => "₹" + n.toLocaleString("en-IN");
