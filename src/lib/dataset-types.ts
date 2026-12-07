export type InsightKind = "up" | "down" | "star" | "alert" | "people";

export interface Insight {
  kind: InsightKind;
  category: string;
  title: string;
  detail: string;
}

export interface ColumnStats {
  column: string;
  type: string;
  mean: string;
  median: string;
  mode?: string;
  std: string;
  min: string;
  max: string;
  missing: number;
  missingPercentage?: number;
  outliers?: number;
}

export interface NumericalColumnStat {
  column: string;
  count: number;
  mean: number | null;
  median: number | null;
  mode?: number | null;
  std: number | null;
  min: number | null;
  max: number | null;
  q1?: number | null;
  q3?: number | null;
  missing: number;
  missingPercentage?: number;
  outlierCount?: number;
}

export interface CategoricalTopValue {
  value: string;
  count: number;
}

export interface CategoricalColumnSummary {
  column: string;
  type: string;
  uniqueCount: number;
  missing: number;
  missingPercentage?: number;
  topValue: string | null;
  topCount: number;
  topValues: CategoricalTopValue[];
}

export interface MissingColumnCount {
  column: string;
  missing: number;
  percentage?: number;
}

export interface OutlierDetail {
  column: string;
  outlierCount: number;
  percentage: number;
  lowerBound: number | null;
  upperBound: number | null;
}

export interface TextIssue {
  column: string;
  whitespaceIssues: number;
  caseVariantGroups: number;
}

export interface DtypeSuggestion {
  column: string;
  currentType: string;
  suggestedType: string;
  reason: string;
}

export interface CorrelationPair {
  columnA: string;
  columnB: string;
  correlation: number;
}

export interface DateTrendSummary {
  dateColumn: string;
  metricColumn: string;
  periodsCount: number;
  peakPeriod: string;
  peakValue: number;
  lowPeriod: string;
  lowValue: number;
  changePercentage: number | null;
}

export interface CleaningStep {
  id: string;
  category?: string;
  title: string;
  desc: string;
}

export interface QualitySnapshot {
  rowCount: number;
  columnCount: number;
  missingCount: number;
  missingPercentage: number;
  duplicateCount: number;
  duplicatePercentage: number;
  qualityScore: number;
}

export interface CleaningSummary {
  before: QualitySnapshot;
  after: QualitySnapshot;
  appliedSteps: string[];
  missingFixedDelta: number;
  duplicatesRemoved: number;
}

export interface TrendPoint {
  label: string;
  value: number;
  secondaryValue?: number;
}

export interface CategoryPoint {
  name: string;
  value: number;
}

export interface HistogramBin {
  range: string;
  count: number;
}

export interface ScatterPoint {
  x: number;
  y: number;
}

export interface CorrelationMatrix {
  labels: string[];
  values: number[][];
}

export interface ActivityPoint {
  day: string;
  datasets: number;
  rows: number;
}

export interface PlotlyFigure {
  data: Array<Record<string, unknown>>;
  layout: Record<string, unknown>;
}

export interface PlotlyChartSpec {
  id: string;
  type: "bar" | "line" | "area" | "pie" | "histogram" | "scatter" | "box" | "heatmap" | "missing";
  title: string;
  subtitle?: string;
  figure: PlotlyFigure;
}

export interface DatasetCharts {
  trend?: {
    title?: string;
    primaryLabel?: string;
    secondaryLabel?: string;
    data: TrendPoint[];
  };
  categoryBreakdown?: {
    title?: string;
    data: CategoryPoint[];
  };
  distributionShare?: {
    title?: string;
    totalLabel?: string;
    data: CategoryPoint[];
  };
  histogram?: {
    title?: string;
    data: HistogramBin[];
  };
  scatter?: {
    title?: string;
    xLabel?: string;
    yLabel?: string;
    data: ScatterPoint[];
  };
  correlation?: CorrelationMatrix;
}

export interface DatasetHistoryItem {
  id: string;
  name: string;
  rows: number;
  cols: number;
  uploadedAt: string;
  status: "Completed" | "Processing" | "Failed" | "Archived";
}

export interface ReportItem {
  id: string;
  title: string;
  dataset: string;
  datasetId?: string;
  date: string;
  pages?: number;
  size?: string;
  sizeBytes?: number;
  fileName?: string;
  downloadUrl?: string;
  pdfBase64?: string;
  blobUrl?: string;
}

export interface ChatMessage {
  role: "user" | "ai";
  text: string;
}

export interface DatasetAnalysis {
  id: string;
  name: string;
  uploadedAt: string;
  status: "Completed" | "Processing" | "Failed";
  sheetName?: string | null;
  sheetNames?: string[];
  rowCount: number;
  columnCount: number;
  missingCount: number;
  missingPercentage?: number;
  duplicateCount: number;
  duplicatePercentage?: number;
  qualityScore?: number;
  columns: string[];
  columnTypes?: Record<string, string>;
  identifierColumns?: string[];
  textColumns?: string[];
  dateColumns?: string[];
  numericalStats?: NumericalColumnStat[];
  categoricalSummaries?: CategoricalColumnSummary[];
  outliers?: OutlierDetail[];
  multivariateOutliers?: number | null;
  textIssues?: TextIssue[];
  dtypeSuggestions?: DtypeSuggestion[];
  topCorrelations?: CorrelationPair[];
  dateTrendSummary?: DateTrendSummary | null;
  previewRows: Record<string, string | number | boolean | null>[];
  statsSummary: ColumnStats[];
  missingByColumn: MissingColumnCount[];
  cleaningSteps: CleaningStep[];
  cleaningSummary?: CleaningSummary | null;
  insights: Insight[];
  insightsMode?: "llm" | "analytical" | null;
  executiveSummary?: {
    headline: string;
    subtext?: string;
    trendsCount: number;
    anomaliesCount: number;
    confidence?: number;
  } | null;
  charts: DatasetCharts;
  plotlyCharts?: PlotlyChartSpec[];
  suggestedQuestions: string[];
}

export interface UserSettings {
  fullName: string;
  email: string;
  autoClean: boolean;
  autoInsights: boolean;
  detectOutliers: boolean;
  emailOnComplete: boolean;
  weeklySummary: boolean;
}
