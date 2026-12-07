from __future__ import annotations

import math
import re
from typing import Any

import numpy as np
import pandas as pd
from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.lib import colors

PALETTE = ["#8b5cf6", "#38bdf8", "#2dd4bf", "#f59e0b", "#ec4899", "#a78bfa", "#60a5fa", "#34d399"]
PDF_COLORS = [
    colors.HexColor("#6d28d9"),
    colors.HexColor("#0284c7"),
    colors.HexColor("#0d9488"),
    colors.HexColor("#d97706"),
    colors.HexColor("#db2777"),
    colors.HexColor("#4f46e5"),
    colors.HexColor("#2563eb"),
]
ID_NAME_RE = re.compile(r"(^|_)(id|uuid|guid|code|key|sku|serial|index|row_num|order_no|invoice_no)$", re.IGNORECASE)
MEAN_METRIC_RE = re.compile(r"(rate|ratio|pct|percent|avg|average|mean|rating|score|price|discount|margin|days|age|duration|temp)", re.IGNORECASE)
PRIMARY_METRIC_RE = re.compile(r"(revenue|sales|profit|amount|total|income|value|spend|cost|units|qty|quantity|count|volume)", re.IGNORECASE)


def _clean_json_value(value: Any) -> Any:
    """Recursively convert NumPy/Pandas scalars and NaN/Inf into JSON-safe Python primitives."""
    if value is None:
        return None
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        num = float(value)
        return None if (math.isnan(num) or math.isinf(num)) else num
    if isinstance(value, dict):
        return {str(k): _clean_json_value(v) for k, v in value.items() if v is not None}
    if isinstance(value, (list, tuple, np.ndarray, pd.Index)):
        return [_clean_json_value(v) for v in value]
    return value


def _base_layout(height: int = 320) -> dict[str, Any]:
    return {
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "font": {"color": "#cbd5e1", "family": "Manrope, sans-serif", "size": 12},
        "height": height,
        "margin": {"l": 54, "r": 24, "t": 20, "b": 48},
        "hovermode": "closest",
        "xaxis": {
            "gridcolor": "rgba(255,255,255,0.08)",
            "zerolinecolor": "rgba(255,255,255,0.12)",
            "automargin": True,
        },
        "yaxis": {
            "gridcolor": "rgba(255,255,255,0.08)",
            "zerolinecolor": "rgba(255,255,255,0.12)",
            "automargin": True,
        },
        "hoverlabel": {"bgcolor": "#1e1b4b", "bordercolor": "#8b5cf6", "font": {"color": "#f8fafc"}},
    }


def is_identifier_column(col_name: str, series: pd.Series) -> bool:
    """Detect identifier/key columns that should not be used in statistical charts."""
    non_null = series.dropna()
    if len(non_null) == 0:
        return False
    unique_ratio = float(non_null.nunique()) / float(len(non_null))
    if ID_NAME_RE.search(col_name.strip()) and unique_ratio >= 0.7:
        return True
    if pd.api.types.is_integer_dtype(series) and unique_ratio == 1.0 and len(non_null) >= 10:
        diffs = non_null.sort_values().diff().dropna()
        if len(diffs) > 0 and bool((diffs == 1).all()):
            return True
    return False


def _choose_aggregation(col_name: str) -> str:
    """Choose 'mean' for rates/prices/ratings/durations and 'sum' for additive quantities."""
    return "mean" if MEAN_METRIC_RE.search(col_name) else "sum"


def _rank_numeric_columns(df: pd.DataFrame, numeric_cols: list[str], identifier_cols: set[str]) -> list[str]:
    """Rank non-identifier numeric columns by analytical relevance and variance."""
    candidates: list[tuple[float, str]] = []
    for col in numeric_cols:
        if col in identifier_cols:
            continue
        vals = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if len(vals) < 2 or vals.nunique() < 2:
            continue
        score = 0.0
        if PRIMARY_METRIC_RE.search(col):
            score += 50.0
        if vals.nunique() > 10:
            score += 20.0
        elif vals.nunique() > 2:
            score += 10.0
        std_val = float(vals.std(ddof=1)) if len(vals) > 1 else 0.0
        if std_val > 0:
            score += min(20.0, math.log10(abs(std_val) + 1.0) * 4.0)
        candidates.append((score, col))
    candidates.sort(key=lambda item: item[0], reverse=True)
    return [col for _, col in candidates]


def _rank_categorical_columns(df: pd.DataFrame, cat_cols: list[str], identifier_cols: set[str]) -> list[str]:
    """Rank categorical columns with healthy cardinality (2..25) for readable comparisons."""
    candidates: list[tuple[float, str]] = []
    for col in cat_cols:
        if col in identifier_cols:
            continue
        non_null = df[col].dropna().astype(str).str.strip()
        non_null = non_null[non_null != ""]
        if len(non_null) < 2:
            continue
        nunique = int(non_null.nunique())
        if nunique < 2 or nunique > 25:
            continue
        if nunique == len(non_null) and len(non_null) > 8:
            continue
        score = 0.0
        if 3 <= nunique <= 10:
            score += 40.0
        elif nunique <= 15:
            score += 25.0
        else:
            score += 10.0
        avg_per_cat = len(non_null) / max(1, nunique)
        score += min(30.0, avg_per_cat * 2.5)
        candidates.append((score, col))
    candidates.sort(key=lambda item: item[0], reverse=True)
    return [col for _, col in candidates]


def _select_scatter_pair(
    ranked_numeric: list[str],
    top_correlations: list[dict[str, Any]],
) -> tuple[str, str, float | None] | None:
    valid_set = set(ranked_numeric)
    for pair in top_correlations:
        a, b = pair.get("columnA"), pair.get("columnB")
        if a in valid_set and b in valid_set and a != b:
            return str(a), str(b), float(pair["correlation"])
    if len(ranked_numeric) >= 2:
        return ranked_numeric[0], ranked_numeric[1], None
    return None


def _select_comparable_box_columns(df: pd.DataFrame, ranked_numeric: list[str]) -> list[str]:
    if not ranked_numeric:
        return []
    primary = ranked_numeric[0]
    p_vals = pd.to_numeric(df[primary], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    p_scale = max(1e-6, float(p_vals.abs().quantile(0.75))) if len(p_vals) > 0 else 1.0

    selected = [primary]
    for col in ranked_numeric[1:]:
        vals = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if len(vals) == 0:
            continue
        scale = max(1e-6, float(vals.abs().quantile(0.75)))
        ratio = max(p_scale / scale, scale / p_scale)
        if ratio <= 25.0:
            selected.append(col)
        if len(selected) >= 4:
            break
    return selected


def _prepare_date_trend_series(
    df: pd.DataFrame,
    date_cols: list[str],
    ranked_numeric: list[str],
) -> tuple[str, str, str, pd.DataFrame] | None:
    if not date_cols or not ranked_numeric:
        return None
    d_col = date_cols[0]
    n_col = ranked_numeric[0]
    agg_mode = _choose_aggregation(n_col)

    parsed_dates = pd.to_datetime(df[d_col], errors="coerce", format="mixed")
    vals = pd.to_numeric(df[n_col], errors="coerce").replace([np.inf, -np.inf], np.nan)
    valid = pd.DataFrame({"date": parsed_dates, "val": vals}).dropna()
    if len(valid) < 2:
        return None

    valid = valid.sort_values("date")
    span_days = (valid["date"].max() - valid["date"].min()).days
    if span_days > 730:
        valid["period"] = valid["date"].dt.to_period("M").astype(str)
    elif span_days > 90:
        valid["period"] = valid["date"].dt.to_period("W").apply(lambda p: p.start_time.strftime("%Y-%m-%d"))
    else:
        valid["period"] = valid["date"].dt.strftime("%Y-%m-%d")

    grouped = valid.groupby("period", sort=True)["val"].agg(["sum", "mean", "count"]).reset_index()
    if len(grouped) < 2:
        return None
    return d_col, n_col, agg_mode, grouped.head(60)


def build_visualization_plan(
    df: pd.DataFrame,
    column_types: dict[str, str],
    date_columns: list[str],
    identifier_columns: list[str],
    top_correlations: list[dict[str, Any]],
) -> dict[str, Any]:
    id_set = set(identifier_columns)
    numeric_cols = [c for c, t in column_types.items() if t == "Numeric"]
    cat_cols = [c for c, t in column_types.items() if t in {"Categorical", "Boolean"}]

    ranked_numeric = _rank_numeric_columns(df, numeric_cols, id_set)
    ranked_cats = _rank_categorical_columns(df, cat_cols, id_set)

    return {
        "rankedNumeric": ranked_numeric,
        "rankedCats": ranked_cats,
        "scatterPair": _select_scatter_pair(ranked_numeric, top_correlations),
        "boxColumns": _select_comparable_box_columns(df, ranked_numeric),
        "dateTrend": _prepare_date_trend_series(df, date_columns, ranked_numeric),
    }


def generate_plotly_visualizations(
    df: pd.DataFrame,
    column_types: dict[str, str],
    date_columns: list[str],
    corr_matrix: dict[str, Any] | None,
    identifier_columns: list[str] | None = None,
    top_correlations: list[dict[str, Any]] | None = None,
    missing_by_column: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """
    Build lightweight Plotly-compatible JSON figures without importing the 50 MB plotly package.
    Rendered interactively on the client with `plotly.js-dist-min`.
    """
    plan = build_visualization_plan(
        df=df,
        column_types=column_types,
        date_columns=date_columns,
        identifier_columns=identifier_columns or [],
        top_correlations=top_correlations or [],
    )
    ranked_numeric: list[str] = plan["rankedNumeric"]
    ranked_cats: list[str] = plan["rankedCats"]
    scatter_pair = plan["scatterPair"]
    box_cols: list[str] = plan["boxColumns"]
    trend = plan["dateTrend"]

    charts: list[dict[str, Any]] = []

    # 1. Date-based Line & Area Trend
    if trend is not None:
        d_col, n_col, agg_mode, grouped = trend
        periods = [str(p) for p in grouped["period"].tolist()]
        metric_col = "mean" if agg_mode == "mean" else "sum"
        agg_label = "Average" if agg_mode == "mean" else "Total"
        y_vals = [round(float(v), 4) for v in grouped[metric_col].tolist()]

        layout = _base_layout(height=320)
        layout["hovermode"] = "x unified"
        layout["xaxis"] = {
            **layout["xaxis"],
            "title": {"text": d_col},
            "rangeslider": {"visible": len(periods) > 12, "thickness": 0.08},
        }
        layout["yaxis"] = {**layout["yaxis"], "title": {"text": f"{agg_label} {n_col}"}}

        charts.append(
            {
                "id": "line_date_trend",
                "type": "line",
                "title": f"{agg_label} {n_col} Over Time",
                "subtitle": f"Aggregated by {d_col} across {len(periods)} periods",
                "figure": _clean_json_value(
                    {
                        "data": [
                            {
                                "type": "scatter",
                                "mode": "lines+markers",
                                "x": periods,
                                "y": y_vals,
                                "name": f"{agg_label} {n_col}",
                                "line": {"color": PALETTE[0], "width": 2.5},
                                "marker": {"size": 6, "color": PALETTE[0]},
                                "fill": "tozeroy",
                                "fillcolor": "rgba(139, 92, 246, 0.14)",
                                "hovertemplate": f"<b>%{{x}}</b><br>{agg_label} {n_col}: %{{y:,.2f}}<extra></extra>",
                            }
                        ],
                        "layout": layout,
                    }
                ),
            }
        )

    # 2. Categorical Bar Comparison
    if ranked_cats:
        primary_cat = ranked_cats[0]
        if ranked_numeric:
            metric = ranked_numeric[0]
            agg_mode = _choose_aggregation(metric)
            agg_label = "Average" if agg_mode == "mean" else "Total"
            grouped_cat = (
                df.assign(_val=pd.to_numeric(df[metric], errors="coerce"))
                .dropna(subset=[primary_cat, "_val"])
                .groupby(df[primary_cat].astype(str).str.strip())["_val"]
                .agg(agg_mode)
                .sort_values(ascending=False)
                .head(12)
            )
            if len(grouped_cat) >= 2:
                layout = _base_layout(height=320)
                layout["xaxis"] = {**layout["xaxis"], "title": {"text": primary_cat}}
                layout["yaxis"] = {**layout["yaxis"], "title": {"text": f"{agg_label} {metric}"}}
                charts.append(
                    {
                        "id": "bar_categorical",
                        "type": "bar",
                        "title": f"{agg_label} {metric} by {primary_cat}",
                        "subtitle": f"Top {len(grouped_cat)} {primary_cat} categories ranked by {agg_label.lower()} {metric}",
                        "figure": _clean_json_value(
                            {
                                "data": [
                                    {
                                        "type": "bar",
                                        "x": grouped_cat.index.tolist(),
                                        "y": [round(float(v), 4) for v in grouped_cat.values],
                                        "marker": {
                                            "color": [PALETTE[i % len(PALETTE)] for i in range(len(grouped_cat))]
                                        },
                                        "hovertemplate": f"<b>%{{x}}</b><br>{agg_label} {metric}: %{{y:,.2f}}<extra></extra>",
                                    }
                                ],
                                "layout": layout,
                            }
                        ),
                    }
                )
        else:
            counts = df[primary_cat].dropna().astype(str).str.strip().value_counts().head(12)
            if len(counts) >= 2:
                layout = _base_layout(height=320)
                layout["xaxis"] = {**layout["xaxis"], "title": {"text": primary_cat}}
                layout["yaxis"] = {**layout["yaxis"], "title": {"text": "Record Count"}}
                charts.append(
                    {
                        "id": "bar_categorical",
                        "type": "bar",
                        "title": f"{primary_cat} Frequency Comparison",
                        "subtitle": f"Top {len(counts)} categories by record count",
                        "figure": _clean_json_value(
                            {
                                "data": [
                                    {
                                        "type": "bar",
                                        "x": counts.index.tolist(),
                                        "y": [int(v) for v in counts.values],
                                        "marker": {"color": [PALETTE[i % len(PALETTE)] for i in range(len(counts))]},
                                        "hovertemplate": "<b>%{x}</b><br>Records: %{y:,}<extra></extra>",
                                    }
                                ],
                                "layout": layout,
                            }
                        ),
                    }
                )

        # 3. Donut / Pie chart
        pie_cat = next((c for c in ranked_cats[1:] if df[c].nunique() <= 8), ranked_cats[0])
        if pie_cat != primary_cat or not ranked_numeric:
            pie_counts = df[pie_cat].dropna().astype(str).str.strip().value_counts().head(7)
            pie_subtitle = f"Record proportion across {pie_cat}"
            pie_title = f"{pie_cat} Share"
        else:
            metric = ranked_numeric[0]
            pie_counts = (
                df.assign(_val=pd.to_numeric(df[metric], errors="coerce"))
                .dropna(subset=[pie_cat, "_val"])
                .groupby(df[pie_cat].astype(str).str.strip())["_val"]
                .sum()
                .clip(lower=0)
                .sort_values(ascending=False)
                .head(7)
            )
            pie_title = f"{metric} Share by {pie_cat}"
            pie_subtitle = f"Proportion of positive {metric} across top {pie_cat} groups"

        if len(pie_counts) >= 2 and float(pie_counts.sum()) > 0:
            charts.append(
                {
                    "id": "pie_proportion",
                    "type": "pie",
                    "title": pie_title,
                    "subtitle": pie_subtitle,
                    "figure": _clean_json_value(
                        {
                            "data": [
                                {
                                    "type": "pie",
                                    "labels": pie_counts.index.tolist(),
                                    "values": [round(float(v), 4) for v in pie_counts.values],
                                    "hole": 0.52,
                                    "marker": {"colors": PALETTE[: len(pie_counts)]},
                                    "textinfo": "percent+label",
                                    "hovertemplate": "<b>%{label}</b><br>Value: %{value:,.2f}<br>Share: %{percent}<extra></extra>",
                                }
                            ],
                            "layout": {
                                "paper_bgcolor": "rgba(0,0,0,0)",
                                "plot_bgcolor": "rgba(0,0,0,0)",
                                "font": {"color": "#cbd5e1", "family": "Manrope, sans-serif", "size": 12},
                                "height": 320,
                                "margin": {"l": 16, "r": 16, "t": 16, "b": 16},
                                "showlegend": True,
                                "legend": {"font": {"color": "#cbd5e1"}},
                                "hoverlabel": {"bgcolor": "#1e1b4b", "bordercolor": "#8b5cf6", "font": {"color": "#f8fafc"}},
                            },
                        }
                    ),
                }
            )

    # 4. Histogram
    if ranked_numeric:
        num_col = ranked_numeric[0]
        vals = pd.to_numeric(df[num_col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if len(vals) >= 3 and vals.nunique() >= 3:
            layout = _base_layout(height=310)
            layout["xaxis"] = {**layout["xaxis"], "title": {"text": num_col}}
            layout["yaxis"] = {**layout["yaxis"], "title": {"text": "Frequency"}}
            charts.append(
                {
                    "id": "histogram_distribution",
                    "type": "histogram",
                    "title": f"{num_col} Distribution",
                    "subtitle": f"Histogram across {len(vals):,} valid numeric observations",
                    "figure": _clean_json_value(
                        {
                            "data": [
                                {
                                    "type": "histogram",
                                    "x": [float(v) for v in vals.tolist()],
                                    "nbinsx": min(24, max(5, int(np.sqrt(len(vals))))),
                                    "marker": {"color": PALETTE[1], "line": {"color": "#0f172a", "width": 1}},
                                    "hovertemplate": f"{num_col}: %{{x}}<br>Count: %{{y:,}}<extra></extra>",
                                }
                            ],
                            "layout": layout,
                        }
                    ),
                }
            )

    # 5. Scatter Plot
    if scatter_pair is not None:
        x_col, y_col, r_val = scatter_pair
        pair_df = (
            df[[x_col, y_col]]
            .apply(pd.to_numeric, errors="coerce")
            .replace([np.inf, -np.inf], np.nan)
            .dropna()
            .head(500)
        )
        if len(pair_df) >= 3:
            layout = _base_layout(height=310)
            layout["xaxis"] = {**layout["xaxis"], "title": {"text": x_col}}
            layout["yaxis"] = {**layout["yaxis"], "title": {"text": y_col}}
            corr_note = f" (Pearson r = {r_val:.2f})" if r_val is not None else ""
            charts.append(
                {
                    "id": "scatter_relationship",
                    "type": "scatter",
                    "title": f"{x_col} vs {y_col}",
                    "subtitle": f"Relationship across {len(pair_df):,} records{corr_note}",
                    "figure": _clean_json_value(
                        {
                            "data": [
                                {
                                    "type": "scatter",
                                    "mode": "markers",
                                    "x": [float(v) for v in pair_df[x_col].tolist()],
                                    "y": [float(v) for v in pair_df[y_col].tolist()],
                                    "marker": {"color": PALETTE[2], "size": 7, "opacity": 0.8},
                                    "hovertemplate": f"{x_col}: %{{x:,.2f}}<br>{y_col}: %{{y:,.2f}}<extra></extra>",
                                }
                            ],
                            "layout": layout,
                        }
                    ),
                }
            )

    # 6. Box Plot
    if box_cols:
        box_traces = []
        for idx, col in enumerate(box_cols):
            vals = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
            if len(vals) >= 3:
                box_traces.append(
                    {
                        "type": "box",
                        "y": [float(v) for v in vals.head(800).tolist()],
                        "name": col,
                        "marker": {"color": PALETTE[idx % len(PALETTE)]},
                        "boxpoints": "outliers",
                    }
                )
        if box_traces:
            layout = _base_layout(height=310)
            layout["yaxis"] = {**layout["yaxis"], "title": {"text": "Value"}}
            charts.append(
                {
                    "id": "box_outliers",
                    "type": "box",
                    "title": "Outlier Detection (Box Plot)",
                    "subtitle": f"Quartiles & IQR outliers for {', '.join(box_cols)}",
                    "figure": _clean_json_value({"data": box_traces, "layout": layout}),
                }
            )

    # 7. Correlation Heatmap
    if corr_matrix and len(corr_matrix.get("labels", [])) >= 2:
        labels = corr_matrix["labels"]
        values = corr_matrix["values"]
        charts.append(
            {
                "id": "heatmap_correlation",
                "type": "heatmap",
                "title": "Correlation Heatmap",
                "subtitle": f"Pearson correlations across {len(labels)} numerical columns",
                "figure": _clean_json_value(
                    {
                        "data": [
                            {
                                "type": "heatmap",
                                "z": values,
                                "x": labels,
                                "y": labels,
                                "colorscale": [[0, "#38bdf8"], [0.5, "#1e1b4b"], [1, "#8b5cf6"]],
                                "zmin": -1,
                                "zmax": 1,
                                "text": [[f"{v:.2f}" for v in row] for row in values],
                                "texttemplate": "%{text}",
                                "hovertemplate": "%{x} × %{y}<br>r = %{z:.2f}<extra></extra>",
                            }
                        ],
                        "layout": _base_layout(height=340),
                    }
                ),
            }
        )

    # 8. Missing-Value Bar Chart
    if missing_by_column:
        top_missing = missing_by_column[:12]
        layout = _base_layout(height=300)
        layout["xaxis"] = {**layout["xaxis"], "title": {"text": "Column"}}
        layout["yaxis"] = {**layout["yaxis"], "title": {"text": "Missing Cells"}}
        charts.append(
            {
                "id": "bar_missing_values",
                "type": "missing",
                "title": "Missing Values by Column",
                "subtitle": f"{len(top_missing)} column(s) contain missing values",
                "figure": _clean_json_value(
                    {
                        "data": [
                            {
                                "type": "bar",
                                "x": [m["column"] for m in top_missing],
                                "y": [int(m["missing"]) for m in top_missing],
                                "customdata": [float(m.get("percentage", 0)) for m in top_missing],
                                "marker": {"color": "#f59e0b"},
                                "hovertemplate": "<b>%{x}</b><br>Missing: %{y:,} (%{customdata}%)<extra></extra>",
                            }
                        ],
                        "layout": layout,
                    }
                ),
            }
        )

    return charts


def _bar_drawing(labels: list[str], values: list[float], bar_color: colors.Color, width: float = 460, height: float = 175) -> Drawing:
    drawing = Drawing(width, height)
    chart = VerticalBarChart()
    chart.x = 46
    chart.y = 32
    chart.width = width - 64
    chart.height = height - 48
    chart.data = [values]
    chart.strokeColor = colors.HexColor("#cbd5e1")
    chart.valueAxis.valueMin = min(0.0, min(values)) if values else 0.0
    chart.valueAxis.labels.fontSize = 7.5
    chart.valueAxis.labels.fillColor = colors.HexColor("#475569")
    chart.categoryAxis.categoryNames = [str(l)[:14] for l in labels]
    chart.categoryAxis.labels.fontSize = 7
    chart.categoryAxis.labels.angle = 20 if len(labels) > 4 else 0
    chart.categoryAxis.labels.boxAnchor = "ne" if len(labels) > 4 else "n"
    chart.categoryAxis.labels.fillColor = colors.HexColor("#475569")
    chart.bars[0].fillColor = bar_color
    chart.bars[0].strokeWidth = 0
    drawing.add(chart)
    return drawing


def _line_drawing(labels: list[str], values: list[float], width: float = 460, height: float = 175) -> Drawing:
    drawing = Drawing(width, height)
    plot = LinePlot()
    plot.x = 46
    plot.y = 30
    plot.width = width - 64
    plot.height = height - 46
    pts = [(float(i), float(v)) for i, v in enumerate(values)]
    plot.data = [pts]
    plot.lines[0].strokeColor = colors.HexColor("#6d28d9")
    plot.lines[0].strokeWidth = 2
    plot.xValueAxis.valueMin = 0
    plot.xValueAxis.valueMax = max(1, len(values) - 1)
    plot.xValueAxis.labels.fontSize = 7
    plot.xValueAxis.labels.fillColor = colors.HexColor("#475569")
    plot.xValueAxis.labelTextFormat = lambda idx: labels[int(round(idx))][:10] if 0 <= int(round(idx)) < len(labels) else ""
    plot.yValueAxis.labels.fontSize = 7.5
    plot.yValueAxis.labels.fillColor = colors.HexColor("#475569")
    drawing.add(plot)
    return drawing


def _pie_drawing(labels: list[str], values: list[float], width: float = 460, height: float = 175) -> Drawing:
    drawing = Drawing(width, height)
    pie = Pie()
    pie.x = 70
    pie.y = 22
    pie.width = 130
    pie.height = 130
    pie.data = values
    pie.labels = None
    pie.slices.strokeWidth = 0.8
    pie.slices.strokeColor = colors.white
    total = sum(values) or 1.0
    for idx in range(len(values)):
        pie.slices[idx].fillColor = PDF_COLORS[idx % len(PDF_COLORS)]
    drawing.add(pie)

    # Legend on the right
    y_cursor = height - 32
    for idx, (lbl, val) in enumerate(zip(labels, values)):
        pct = (val / total) * 100
        c = PDF_COLORS[idx % len(PDF_COLORS)]
        drawing.add(Rect(230, y_cursor, 9, 9, fillColor=c, strokeWidth=0))
        drawing.add(String(245, y_cursor + 1, f"{str(lbl)[:22]} ({pct:.1f}%)", fontName="Helvetica", fontSize=8, fillColor=colors.HexColor("#1e293b")))
        y_cursor -= 18
        if y_cursor < 14:
            break
    return drawing


def _heatmap_drawing(labels: list[str], matrix: list[list[float]], width: float = 460, height: float = 200) -> Drawing:
    drawing = Drawing(width, height)
    n = len(labels)
    left_margin = 92
    bottom_margin = 34
    grid_w = min(width - left_margin - 20, 260)
    grid_h = height - bottom_margin - 16
    cell_w = grid_w / n
    cell_h = grid_h / n

    for i in range(n):
        drawing.add(String(left_margin - 6, bottom_margin + (n - 1 - i + 0.35) * cell_h, labels[i][:14], fontName="Helvetica", fontSize=7.5, textAnchor="end", fillColor=colors.HexColor("#334155")))
        drawing.add(String(left_margin + (i + 0.5) * cell_w, bottom_margin - 12, labels[i][:9], fontName="Helvetica", fontSize=7, textAnchor="middle", fillColor=colors.HexColor("#334155")))
        for j in range(n):
            val = float(matrix[i][j])
            if val >= 0:
                intensity = min(1.0, val)
                bg = colors.Color(0.95 - 0.52 * intensity, 0.94 - 0.78 * intensity, 0.98 - 0.13 * intensity)
            else:
                intensity = min(1.0, abs(val))
                bg = colors.Color(0.95 - 0.90 * intensity, 0.94 - 0.25 * intensity, 0.98 - 0.05 * intensity)
            x = left_margin + j * cell_w
            y = bottom_margin + (n - 1 - i) * cell_h
            drawing.add(Rect(x, y, cell_w, cell_h, fillColor=bg, strokeColor=colors.white, strokeWidth=1))
            txt_color = colors.white if abs(val) > 0.55 else colors.HexColor("#0f172a")
            drawing.add(String(x + cell_w / 2, y + cell_h * 0.35, f"{val:.2f}", fontName="Helvetica-Bold", fontSize=7.5, textAnchor="middle", fillColor=txt_color))
    return drawing


def _scatter_drawing(xs: list[float], ys: list[float], x_label: str, y_label: str, width: float = 460, height: float = 175) -> Drawing:
    drawing = Drawing(width, height)
    left, bottom, w, h = 48.0, 28.0, width - 70.0, height - 44.0
    drawing.add(Line(left, bottom, left + w, bottom, strokeColor=colors.HexColor("#94a3b8"), strokeWidth=1))
    drawing.add(Line(left, bottom, left, bottom + h, strokeColor=colors.HexColor("#94a3b8"), strokeWidth=1))

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = (max_x - min_x) or 1.0
    span_y = (max_y - min_y) or 1.0

    for xv, yv in zip(xs[:250], ys[:250]):
        px = left + ((xv - min_x) / span_x) * (w - 8) + 4
        py = bottom + ((yv - min_y) / span_y) * (h - 8) + 4
        drawing.add(Circle(px, py, 2.3, fillColor=colors.HexColor("#0d9488"), strokeWidth=0))

    drawing.add(String(left + w / 2, 10, x_label[:28], fontName="Helvetica", fontSize=8, textAnchor="middle", fillColor=colors.HexColor("#475569")))
    drawing.add(String(left, bottom + h + 6, y_label[:28], fontName="Helvetica", fontSize=8, fillColor=colors.HexColor("#475569")))
    return drawing


def render_charts_to_flowables(df: pd.DataFrame | None, analysis: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Build crisp ReportLab vector chart Drawing objects directly from the uploaded DataFrame
    or pre-calculated analysis payload (stateless-safe for Vercel).
    """
    rendered: list[dict[str, Any]] = []

    if df is not None and len(df) > 0:
        column_types: dict[str, str] = analysis.get("columnTypes", {})
        date_columns: list[str] = analysis.get("dateColumns", [])
        identifier_columns: list[str] = analysis.get("identifierColumns", [])
        top_correlations: list[dict[str, Any]] = analysis.get("topCorrelations", [])

        plan = build_visualization_plan(
            df=df,
            column_types=column_types,
            date_columns=date_columns,
            identifier_columns=identifier_columns,
            top_correlations=top_correlations,
        )
        ranked_numeric: list[str] = plan["rankedNumeric"]
        ranked_cats: list[str] = plan["rankedCats"]
        scatter_pair = plan["scatterPair"]
        trend = plan["dateTrend"]

        if trend is not None:
            d_col, n_col, agg_mode, grouped = trend
            metric_col = "mean" if agg_mode == "mean" else "sum"
            agg_label = "Average" if agg_mode == "mean" else "Total"
            rendered.append(
                {
                    "title": f"Time-Series Trend: {agg_label} {n_col} Over {d_col}",
                    "caption": f"Grouped by {d_col} across {len(grouped)} periods.",
                    "drawing": _line_drawing(grouped["period"].astype(str).tolist(), [float(v) for v in grouped[metric_col].tolist()]),
                }
            )

        if ranked_cats:
            col = ranked_cats[0]
            if ranked_numeric:
                metric = ranked_numeric[0]
                agg_mode = _choose_aggregation(metric)
                agg_label = "Average" if agg_mode == "mean" else "Total"
                grouped_cat = (
                    df.assign(_val=pd.to_numeric(df[metric], errors="coerce"))
                    .dropna(subset=[col, "_val"])
                    .groupby(df[col].astype(str).str.strip())["_val"]
                    .agg(agg_mode)
                    .sort_values(ascending=False)
                    .head(8)
                )
                if len(grouped_cat) >= 2:
                    rendered.append(
                        {
                            "title": f"Category Comparison: {agg_label} {metric} by {col}",
                            "caption": f"Top {len(grouped_cat)} {col} categories.",
                            "drawing": _bar_drawing(grouped_cat.index.tolist(), [float(v) for v in grouped_cat.values], PDF_COLORS[0]),
                        }
                    )
            else:
                counts = df[col].dropna().astype(str).str.strip().value_counts().head(8)
                if len(counts) >= 2:
                    rendered.append(
                        {
                            "title": f"Category Breakdown: {col}",
                            "caption": f"Frequency of top {len(counts)} categories.",
                            "drawing": _bar_drawing(counts.index.tolist(), [float(v) for v in counts.values], PDF_COLORS[0]),
                        }
                    )

            pie_cat = next((c for c in ranked_cats[1:] if df[c].nunique() <= 8), ranked_cats[0])
            pie_counts = df[pie_cat].dropna().astype(str).str.strip().value_counts().head(6)
            if len(pie_counts) >= 2:
                rendered.append(
                    {
                        "title": f"Proportion Share: {pie_cat}",
                        "caption": f"Distribution across top {len(pie_counts)} {pie_cat} categories.",
                        "drawing": _pie_drawing(pie_counts.index.tolist(), [float(v) for v in pie_counts.values]),
                    }
                )

        if ranked_numeric:
            col = ranked_numeric[0]
            vals = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
            if len(vals) >= 3 and vals.nunique() >= 3:
                counts, edges = np.histogram(vals.values, bins=min(10, max(4, int(np.sqrt(len(vals))))))
                bin_labels = [f"{edges[i]:.0f}-{edges[i + 1]:.0f}" for i in range(len(counts))]
                rendered.append(
                    {
                        "title": f"Distribution Histogram: {col}",
                        "caption": f"Histogram across {len(vals):,} valid numeric observations.",
                        "drawing": _bar_drawing(bin_labels, [float(c) for c in counts], PDF_COLORS[1]),
                    }
                )

        if scatter_pair is not None:
            x_col, y_col, r_val = scatter_pair
            pair_df = df[[x_col, y_col]].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna().head(250)
            if len(pair_df) >= 3:
                note = f" (r = {r_val:.2f})" if r_val is not None else ""
                rendered.append(
                    {
                        "title": f"Scatter Relationship: {x_col} vs {y_col}",
                        "caption": f"Observed relationship across {len(pair_df):,} records{note}.",
                        "drawing": _scatter_drawing(
                            [float(v) for v in pair_df[x_col].tolist()],
                            [float(v) for v in pair_df[y_col].tolist()],
                            x_col,
                            y_col,
                        ),
                    }
                )
    else:
        # Stateless fallback when df is not cached on a cold serverless instance: use precomputed chart summaries
        charts = analysis.get("charts", {})
        trend = charts.get("trend")
        if trend and trend.get("data"):
            rendered.append(
                {
                    "title": trend.get("title", "Trend Overview"),
                    "caption": "Calculated trend from uploaded dataset.",
                    "drawing": _line_drawing(
                        [str(d["label"]) for d in trend["data"]],
                        [float(d["value"]) for d in trend["data"]],
                    ),
                }
            )
        cat = charts.get("categoryBreakdown")
        if cat and cat.get("data"):
            rendered.append(
                {
                    "title": cat.get("title", "Category Breakdown"),
                    "caption": "Category distribution from uploaded dataset.",
                    "drawing": _bar_drawing(
                        [str(d["name"]) for d in cat["data"]],
                        [float(d["value"]) for d in cat["data"]],
                        PDF_COLORS[0],
                    ),
                }
            )
        hist = charts.get("histogram")
        if hist and hist.get("data"):
            rendered.append(
                {
                    "title": hist.get("title", "Histogram"),
                    "caption": "Numeric distribution bins.",
                    "drawing": _bar_drawing(
                        [str(d["range"]) for d in hist["data"]],
                        [float(d["count"]) for d in hist["data"]],
                        PDF_COLORS[1],
                    ),
                }
            )

    corr = analysis.get("charts", {}).get("correlation")
    if corr and len(corr.get("labels", [])) >= 2:
        rendered.append(
            {
                "title": "Correlation Heatmap",
                "caption": "Pairwise Pearson correlation coefficients across non-ID numeric columns.",
                "drawing": _heatmap_drawing(corr["labels"], corr["values"]),
            }
        )

    missing_cols = analysis.get("missingByColumn", [])[:8]
    if missing_cols:
        rendered.append(
            {
                "title": "Missing Value Breakdown",
                "caption": "Columns with the highest missing cell counts.",
                "drawing": _bar_drawing(
                    [m["column"] for m in missing_cols],
                    [float(m["missing"]) for m in missing_cols],
                    PDF_COLORS[3],
                ),
            }
        )

    return rendered
