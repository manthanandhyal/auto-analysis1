from __future__ import annotations

import json
import math
import re
from io import BytesIO
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.utils

PALETTE = ["#8b5cf6", "#38bdf8", "#2dd4bf", "#f59e0b", "#ec4899", "#a78bfa", "#60a5fa", "#34d399"]
ID_NAME_RE = re.compile(r"(^|_)(id|uuid|guid|code|key|sku|serial|index|row_num|order_no|invoice_no)$", re.IGNORECASE)
MEAN_METRIC_RE = re.compile(r"(rate|ratio|pct|percent|avg|average|mean|rating|score|price|discount|margin|days|age|duration|temp)", re.IGNORECASE)
PRIMARY_METRIC_RE = re.compile(r"(revenue|sales|profit|amount|total|income|value|spend|cost|units|qty|quantity|count|volume)", re.IGNORECASE)


def _plotly_to_clean_json(fig: go.Figure) -> dict[str, Any]:
    """Serialize a Plotly Figure to plain JSON-safe dicts without NaN/ndarray objects."""
    raw = json.loads(json.dumps(fig.to_plotly_json(), cls=plotly.utils.PlotlyJSONEncoder, allow_nan=False))
    return {"data": raw.get("data", []), "layout": raw.get("layout", {})}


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
        # Avoid almost-unique strings in small datasets unless small dataset has repeats
        if nunique == len(non_null) and len(non_null) > 8:
            continue
        score = 0.0
        if 3 <= nunique <= 10:
            score += 40.0
        elif nunique <= 15:
            score += 25.0
        else:
            score += 10.0
        # Reward repeated observations per category
        avg_per_cat = len(non_null) / max(1, nunique)
        score += min(30.0, avg_per_cat * 2.5)
        candidates.append((score, col))
    candidates.sort(key=lambda item: item[0], reverse=True)
    return [col for _, col in candidates]


def _select_scatter_pair(
    ranked_numeric: list[str],
    top_correlations: list[dict[str, Any]],
) -> tuple[str, str, float | None] | None:
    """Pick the most informative numerical pair (strongest correlation among non-ID numeric cols)."""
    valid_set = set(ranked_numeric)
    for pair in top_correlations:
        a, b = pair.get("columnA"), pair.get("columnB")
        if a in valid_set and b in valid_set and a != b:
            return str(a), str(b), float(pair["correlation"])
    if len(ranked_numeric) >= 2:
        return ranked_numeric[0], ranked_numeric[1], None
    return None


def _select_comparable_box_columns(df: pd.DataFrame, ranked_numeric: list[str]) -> list[str]:
    """Select up to 4 numeric columns on comparable scales so box plots remain readable."""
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
    """Compute chronological trend dataframe with adaptive granularity and aggregation."""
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
    """Determine optimal columns, aggregations, and chart suitability for the dataset."""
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
    Automatically select and generate adaptive interactive Plotly charts
    tailored strictly to the uploaded dataset's actual columns and data types.
    Avoids meaningless ID charts and skips chart types lacking suitable columns.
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

    # 1. Line chart: Date-based trend (only when datetime + non-ID numeric columns exist)
    if trend is not None:
        d_col, n_col, agg_mode, grouped = trend
        periods = grouped["period"].tolist()
        metric_col = "mean" if agg_mode == "mean" else "sum"
        agg_label = "Average" if agg_mode == "mean" else "Total"
        y_vals = [round(float(v), 4) for v in grouped[metric_col].tolist()]

        fig_line = go.Figure(
            data=[
                go.Scatter(
                    x=periods,
                    y=y_vals,
                    mode="lines+markers",
                    name=f"{agg_label} {n_col}",
                    line={"color": PALETTE[0], "width": 2.5},
                    marker={"size": 6, "color": PALETTE[0]},
                    fill="tozeroy",
                    fillcolor="rgba(139, 92, 246, 0.14)",
                    hovertemplate=f"<b>%{{x}}</b><br>{agg_label} {n_col}: %{{y:,.2f}}<extra></extra>",
                )
            ],
            layout=_base_layout(height=320),
        )
        fig_line.update_layout(
            xaxis_title=d_col,
            yaxis_title=f"{agg_label} {n_col}",
            hovermode="x unified",
            xaxis={
                **_base_layout()["xaxis"],
                "rangeslider": {"visible": len(periods) > 12, "thickness": 0.08},
            },
        )
        charts.append(
            {
                "id": "line_date_trend",
                "type": "line",
                "title": f"{agg_label} {n_col} Over Time",
                "subtitle": f"Aggregated by {d_col} across {len(periods)} periods",
                "figure": _plotly_to_clean_json(fig_line),
            }
        )

    # 2. Bar chart: Categorical comparison (aggregated metric if numeric exists, else count)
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
                fig_bar = go.Figure(
                    data=[
                        go.Bar(
                            x=grouped_cat.index.tolist(),
                            y=[round(float(v), 4) for v in grouped_cat.values],
                            marker={"color": [PALETTE[i % len(PALETTE)] for i in range(len(grouped_cat))]},
                            hovertemplate=f"<b>%{{x}}</b><br>{agg_label} {metric}: %{{y:,.2f}}<extra></extra>",
                        )
                    ],
                    layout=_base_layout(height=320),
                )
                fig_bar.update_layout(xaxis_title=primary_cat, yaxis_title=f"{agg_label} {metric}")
                charts.append(
                    {
                        "id": "bar_categorical",
                        "type": "bar",
                        "title": f"{agg_label} {metric} by {primary_cat}",
                        "subtitle": f"Top {len(grouped_cat)} {primary_cat} categories ranked by {agg_label.lower()} {metric}",
                        "figure": _plotly_to_clean_json(fig_bar),
                    }
                )
        else:
            counts = df[primary_cat].dropna().astype(str).str.strip().value_counts().head(12)
            if len(counts) >= 2:
                fig_bar = go.Figure(
                    data=[
                        go.Bar(
                            x=counts.index.tolist(),
                            y=[int(v) for v in counts.values],
                            marker={"color": [PALETTE[i % len(PALETTE)] for i in range(len(counts))]},
                            hovertemplate="<b>%{x}</b><br>Records: %{y:,}<extra></extra>",
                        )
                    ],
                    layout=_base_layout(height=320),
                )
                fig_bar.update_layout(xaxis_title=primary_cat, yaxis_title="Record Count")
                charts.append(
                    {
                        "id": "bar_categorical",
                        "type": "bar",
                        "title": f"{primary_cat} Frequency Comparison",
                        "subtitle": f"Top {len(counts)} categories by record count",
                        "figure": _plotly_to_clean_json(fig_bar),
                    }
                )

        # 3. Pie chart: Proportion across secondary category (or primary category counts if only 1)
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
            fig_pie = go.Figure(
                data=[
                    go.Pie(
                        labels=pie_counts.index.tolist(),
                        values=[round(float(v), 4) for v in pie_counts.values],
                        hole=0.52,
                        marker={"colors": PALETTE[: len(pie_counts)]},
                        textinfo="percent+label",
                        hovertemplate="<b>%{label}</b><br>Value: %{value:,.2f}<br>Share: %{percent}<extra></extra>",
                    )
                ],
                layout={
                    "paper_bgcolor": "rgba(0,0,0,0)",
                    "plot_bgcolor": "rgba(0,0,0,0)",
                    "font": {"color": "#cbd5e1", "family": "Manrope, sans-serif", "size": 12},
                    "height": 320,
                    "margin": {"l": 16, "r": 16, "t": 16, "b": 16},
                    "showlegend": True,
                    "legend": {"font": {"color": "#cbd5e1"}},
                    "hoverlabel": {"bgcolor": "#1e1b4b", "bordercolor": "#8b5cf6", "font": {"color": "#f8fafc"}},
                },
            )
            charts.append(
                {
                    "id": "pie_proportion",
                    "type": "pie",
                    "title": pie_title,
                    "subtitle": pie_subtitle,
                    "figure": _plotly_to_clean_json(fig_pie),
                }
            )

    # 4. Histogram: Numerical distribution of primary numeric metric
    if ranked_numeric:
        num_col = ranked_numeric[0]
        vals = pd.to_numeric(df[num_col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if len(vals) >= 3 and vals.nunique() >= 3:
            fig_hist = go.Figure(
                data=[
                    go.Histogram(
                        x=[float(v) for v in vals.tolist()],
                        nbinsx=min(24, max(5, int(np.sqrt(len(vals))))),
                        marker={"color": PALETTE[1], "line": {"color": "#0f172a", "width": 1}},
                        hovertemplate=f"{num_col}: %{{x}}<br>Count: %{{y:,}}<extra></extra>",
                    )
                ],
                layout=_base_layout(height=310),
            )
            fig_hist.update_layout(xaxis_title=num_col, yaxis_title="Frequency")
            charts.append(
                {
                    "id": "histogram_distribution",
                    "type": "histogram",
                    "title": f"{num_col} Distribution",
                    "subtitle": f"Histogram across {len(vals):,} valid numeric observations",
                    "figure": _plotly_to_clean_json(fig_hist),
                }
            )

    # 5. Scatter plot: Strongest relationship between two non-ID numerical columns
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
            fig_scatter = go.Figure(
                data=[
                    go.Scatter(
                        x=[float(v) for v in pair_df[x_col].tolist()],
                        y=[float(v) for v in pair_df[y_col].tolist()],
                        mode="markers",
                        marker={"color": PALETTE[2], "size": 7, "opacity": 0.8},
                        hovertemplate=f"{x_col}: %{{x:,.2f}}<br>{y_col}: %{{y:,.2f}}<extra></extra>",
                    )
                ],
                layout=_base_layout(height=310),
            )
            fig_scatter.update_layout(xaxis_title=x_col, yaxis_title=y_col)
            corr_note = f" (Pearson r = {r_val:.2f})" if r_val is not None else ""
            charts.append(
                {
                    "id": "scatter_relationship",
                    "type": "scatter",
                    "title": f"{x_col} vs {y_col}",
                    "subtitle": f"Relationship across {len(pair_df):,} records{corr_note}",
                    "figure": _plotly_to_clean_json(fig_scatter),
                }
            )

    # 6. Box plot: Outlier detection across comparable-scale numeric columns
    if box_cols:
        box_traces = []
        for idx, col in enumerate(box_cols):
            vals = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
            if len(vals) >= 3:
                box_traces.append(
                    go.Box(
                        y=[float(v) for v in vals.head(800).tolist()],
                        name=col,
                        marker={"color": PALETTE[idx % len(PALETTE)]},
                        boxpoints="outliers",
                    )
                )
        if box_traces:
            fig_box = go.Figure(data=box_traces, layout=_base_layout(height=310))
            fig_box.update_layout(yaxis_title="Value")
            charts.append(
                {
                    "id": "box_outliers",
                    "type": "box",
                    "title": "Outlier Detection (Box Plot)",
                    "subtitle": f"Quartiles & IQR outliers for {', '.join(box_cols)}",
                    "figure": _plotly_to_clean_json(fig_box),
                }
            )

    # 7. Correlation Heatmap: Non-ID numeric columns (only when >= 2 valid numeric columns)
    if corr_matrix and len(corr_matrix.get("labels", [])) >= 2:
        labels = corr_matrix["labels"]
        values = corr_matrix["values"]
        fig_heat = go.Figure(
            data=[
                go.Heatmap(
                    z=values,
                    x=labels,
                    y=labels,
                    colorscale=[[0, "#38bdf8"], [0.5, "#1e1b4b"], [1, "#8b5cf6"]],
                    zmin=-1,
                    zmax=1,
                    text=[[f"{v:.2f}" for v in row] for row in values],
                    texttemplate="%{text}",
                    hovertemplate="%{x} × %{y}<br>r = %{z:.2f}<extra></extra>",
                )
            ],
            layout=_base_layout(height=340),
        )
        charts.append(
            {
                "id": "heatmap_correlation",
                "type": "heatmap",
                "title": "Correlation Heatmap",
                "subtitle": f"Pearson correlations across {len(labels)} numerical columns",
                "figure": _plotly_to_clean_json(fig_heat),
            }
        )

    # 8. Missing-value visualization (generated ONLY when missing values actually exist)
    if missing_by_column:
        top_missing = missing_by_column[:12]
        fig_missing = go.Figure(
            data=[
                go.Bar(
                    x=[m["column"] for m in top_missing],
                    y=[int(m["missing"]) for m in top_missing],
                    customdata=[float(m.get("percentage", 0)) for m in top_missing],
                    marker={"color": "#f59e0b"},
                    hovertemplate="<b>%{x}</b><br>Missing: %{y:,} (%{customdata}%)<extra></extra>",
                )
            ],
            layout=_base_layout(height=300),
        )
        fig_missing.update_layout(xaxis_title="Column", yaxis_title="Missing Cells")
        charts.append(
            {
                "id": "bar_missing_values",
                "type": "missing",
                "title": "Missing Values by Column",
                "subtitle": f"{len(top_missing)} column(s) contain missing values",
                "figure": _plotly_to_clean_json(fig_missing),
            }
        )

    return charts


def render_charts_to_png(df: pd.DataFrame, analysis: dict[str, Any]) -> list[dict[str, Any]]:
    """Render high-DPI PNG chart images aligned with the intelligent visualization plan for PDF export."""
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

    rendered: list[dict[str, Any]] = []

    def _save_fig(fig: plt.Figure, title: str, caption: str) -> None:
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=160, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        rendered.append({"title": title, "caption": caption, "buffer": buf})

    # 1. Date Trend Line Chart
    if trend is not None:
        d_col, n_col, agg_mode, grouped = trend
        metric_col = "mean" if agg_mode == "mean" else "sum"
        agg_label = "Average" if agg_mode == "mean" else "Total"
        fig, ax = plt.subplots(figsize=(6.4, 3.2))
        x = np.arange(len(grouped))
        y = grouped[metric_col].values
        ax.plot(x, y, marker="o", color="#4f46e5", linewidth=2, markersize=4)
        ax.fill_between(x, y, color="#6366f1", alpha=0.16)
        step = max(1, len(grouped) // 8)
        ax.set_xticks(x[::step])
        ax.set_xticklabels(grouped["period"].iloc[::step], rotation=25, fontsize=8)
        ax.set_title(f"{agg_label} {n_col} Over {d_col}", fontsize=11, fontweight="bold", color="#1e1b4b")
        ax.set_ylabel(f"{agg_label} {n_col}", fontsize=9, color="#334155")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        _save_fig(fig, f"Time-Series Trend: {agg_label} {n_col}", f"Grouped by {d_col} across {len(grouped)} periods.")

    # 2. Categorical Comparison Bar Chart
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
                fig, ax = plt.subplots(figsize=(6.4, 3.2))
                ax.bar(grouped_cat.index.tolist(), grouped_cat.values, color="#6d28d9", alpha=0.88)
                ax.set_title(f"{agg_label} {metric} by {col}", fontsize=11, fontweight="bold", color="#1e1b4b")
                ax.set_ylabel(f"{agg_label} {metric}", fontsize=9, color="#334155")
                ax.tick_params(axis="x", rotation=25, labelsize=8)
                ax.grid(axis="y", linestyle="--", alpha=0.35)
                ax.spines["top"].set_visible(False)
                ax.spines["right"].set_visible(False)
                _save_fig(fig, f"Category Comparison: {agg_label} {metric} by {col}", f"Top {len(grouped_cat)} {col} categories.")
        else:
            counts = df[col].dropna().astype(str).str.strip().value_counts().head(8)
            if len(counts) >= 2:
                fig, ax = plt.subplots(figsize=(6.4, 3.2))
                ax.bar(counts.index.tolist(), counts.values, color="#6d28d9", alpha=0.88)
                ax.set_title(f"Top Categories in {col}", fontsize=11, fontweight="bold", color="#1e1b4b")
                ax.set_ylabel("Count", fontsize=9, color="#334155")
                ax.tick_params(axis="x", rotation=25, labelsize=8)
                ax.grid(axis="y", linestyle="--", alpha=0.35)
                ax.spines["top"].set_visible(False)
                ax.spines["right"].set_visible(False)
                _save_fig(fig, f"Category Breakdown: {col}", f"Frequency of top {len(counts)} categories.")

    # 3. Primary Numeric Histogram
    if ranked_numeric:
        col = ranked_numeric[0]
        vals = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if len(vals) >= 3 and vals.nunique() >= 3:
            fig, ax = plt.subplots(figsize=(6.4, 3.2))
            ax.hist(vals.values, bins=min(15, max(5, int(np.sqrt(len(vals))))), color="#0284c7", edgecolor="white", alpha=0.88)
            ax.set_title(f"Distribution of {col}", fontsize=11, fontweight="bold", color="#1e1b4b")
            ax.set_xlabel(col, fontsize=9, color="#334155")
            ax.set_ylabel("Frequency", fontsize=9, color="#334155")
            ax.grid(axis="y", linestyle="--", alpha=0.35)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            _save_fig(fig, f"Distribution Histogram: {col}", f"Histogram across {len(vals):,} valid numeric observations.")

    # 4. Scatter Relationship
    if scatter_pair is not None:
        x_col, y_col, r_val = scatter_pair
        pair_df = df[[x_col, y_col]].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna().head(300)
        if len(pair_df) >= 3:
            fig, ax = plt.subplots(figsize=(6.4, 3.2))
            ax.scatter(pair_df[x_col], pair_df[y_col], color="#0d9488", alpha=0.72, s=22)
            ax.set_title(f"{x_col} vs {y_col}", fontsize=11, fontweight="bold", color="#1e1b4b")
            ax.set_xlabel(x_col, fontsize=9, color="#334155")
            ax.set_ylabel(y_col, fontsize=9, color="#334155")
            ax.grid(linestyle="--", alpha=0.35)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            note = f" (r = {r_val:.2f})" if r_val is not None else ""
            _save_fig(fig, f"Scatter Relationship: {x_col} vs {y_col}", f"Observed relationship across {len(pair_df):,} records{note}.")

    # 5. Correlation Heatmap
    corr = analysis.get("charts", {}).get("correlation")
    if corr and len(corr.get("labels", [])) >= 2:
        labels = corr["labels"]
        mat = np.array(corr["values"], dtype=float)
        fig, ax = plt.subplots(figsize=(5.8, 4.0))
        im = ax.imshow(mat, cmap="coolwarm", vmin=-1, vmax=1)
        ax.set_xticks(np.arange(len(labels)))
        ax.set_yticks(np.arange(len(labels)))
        ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
        ax.set_yticklabels(labels, fontsize=8)
        for i in range(len(labels)):
            for j in range(len(labels)):
                val = mat[i, j]
                txt_color = "white" if abs(val) > 0.55 else "#0f172a"
                ax.text(j, i, f"{val:.2f}", ha="center", va="center", color=txt_color, fontsize=8)
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        ax.set_title("Numeric Correlation Matrix", fontsize=11, fontweight="bold", color="#1e1b4b")
        _save_fig(fig, "Correlation Heatmap", "Pairwise Pearson correlation coefficients across non-ID numeric columns.")

    # 6. Missing Values Bar Chart (if missing values exist)
    missing_cols = analysis.get("missingByColumn", [])[:8]
    if missing_cols:
        fig, ax = plt.subplots(figsize=(6.4, 3.0))
        labels = [m["column"] for m in reversed(missing_cols)]
        counts = [m["missing"] for m in reversed(missing_cols)]
        ax.barh(labels, counts, color="#f59e0b", alpha=0.9)
        ax.set_title("Missing Values by Column", fontsize=11, fontweight="bold", color="#1e1b4b")
        ax.set_xlabel("Missing Cells", fontsize=9, color="#334155")
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        _save_fig(fig, "Missing Value Breakdown", "Columns with the highest missing cell counts.")

    return rendered
