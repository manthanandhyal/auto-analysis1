from __future__ import annotations

import datetime as dt
import math
import re
import uuid
from io import BytesIO
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from app.services.visualization_service import generate_plotly_visualizations, is_identifier_column

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
NUMERIC_STRING_RE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")
NUMERIC_FORMATTED_RE = re.compile(r"^[+-]?[\$€£₹]?\s*\d{1,3}(,\d{3})*(\.\d+)?$|^[+-]?[\$€£₹]?\s*\d+(\.\d+)?$")


class DatasetValidationError(Exception):
    """Raised when an uploaded dataset fails validation or parsing."""


def _sanitize_columns(raw_columns: pd.Index) -> list[str]:
    """Convert column headers to unique, non-empty strings."""
    seen: dict[str, int] = {}
    cleaned: list[str] = []
    for idx, col in enumerate(raw_columns):
        base = str(col).strip() if col is not None and not (isinstance(col, float) and math.isnan(col)) else ""
        if not base or base.startswith("Unnamed:"):
            base = f"Column_{idx + 1}"
        count = seen.get(base, 0) + 1
        seen[base] = count
        cleaned.append(base if count == 1 else f"{base} ({count})")
    return cleaned


def _serialize_cell(value: Any) -> str | int | float | bool | None:
    """Serialize Pandas/NumPy cell values into valid JSON primitives."""
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    if isinstance(value, (pd.Timestamp, dt.datetime)):
        if value.hour == 0 and value.minute == 0 and value.second == 0 and value.microsecond == 0:
            return value.date().isoformat()
        return value.isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        num = float(value)
        return None if (math.isnan(num) or math.isinf(num)) else round(num, 6)
    return str(value)


def _format_number(value: float | None) -> str:
    """Format numeric summary metrics cleanly without NaN/Inf."""
    if value is None or math.isnan(value) or math.isinf(value):
        return "—"
    if abs(value) >= 1000:
        return f"{value:,.2f}".rstrip("0").rstrip(".")
    if float(value).is_integer():
        return f"{int(value):,}"
    return f"{value:.4f}".rstrip("0").rstrip(".")


def _is_date_series(series: pd.Series) -> bool:
    """Identify whether a series is datetime or reliably parses as dates."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return True
    if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
        return False

    non_null = [str(v).strip() for v in series.dropna().head(200) if str(v).strip()]
    if not non_null:
        return False

    non_numeric = [v for v in non_null if not NUMERIC_STRING_RE.match(v)]
    if len(non_numeric) < max(1, int(len(non_null) * 0.8)):
        return False

    try:
        parsed = pd.to_datetime(pd.Series(non_numeric), errors="coerce", format="mixed")
    except Exception:
        return False

    success_rate = float(parsed.notna().mean()) if len(parsed) > 0 else 0.0
    return success_rate >= 0.8


def _is_numeric_text_series(series: pd.Series) -> bool:
    """Detect text columns whose values represent numbers (e.g. '$1,200.50')."""
    if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
        return False
    non_null = [str(v).strip() for v in series.dropna().head(200) if str(v).strip()]
    if not non_null:
        return False
    matches = sum(1 for v in non_null if NUMERIC_FORMATTED_RE.match(v))
    return (matches / len(non_null)) >= 0.85


def _detect_inconsistent_text(series: pd.Series) -> tuple[int, int]:
    """Return (whitespace_issue_count, case_variant_groups) for a text series."""
    if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
        return 0, 0
    non_null = series.dropna().astype(str)
    if len(non_null) == 0:
        return 0, 0

    whitespace_issues = int((non_null != non_null.str.strip()).sum())
    stripped = non_null.str.strip()
    unique_raw = stripped[stripped != ""].unique()
    case_groups: dict[str, set[str]] = {}
    for val in unique_raw:
        key = " ".join(val.lower().split())
        case_groups.setdefault(key, set()).add(val)
    case_variants = sum(1 for variants in case_groups.values() if len(variants) > 1)
    return whitespace_issues, case_variants


def _infer_column_type(col_name: str, series: pd.Series) -> str:
    """Classify a Pandas Series into Numeric, DateTime, Boolean, Categorical, or Text."""
    if pd.api.types.is_bool_dtype(series):
        return "Boolean"
    if pd.api.types.is_numeric_dtype(series):
        return "Numeric"
    if _is_date_series(series):
        return "DateTime"
    non_null = series.dropna().astype(str).str.strip()
    non_null = non_null[non_null != ""]
    if len(non_null) > 0:
        nunique = int(non_null.nunique())
        unique_ratio = nunique / float(len(non_null))
        avg_len = float(non_null.str.len().mean())
        if avg_len > 45 or (nunique > 25 and unique_ratio > 0.75) or is_identifier_column(col_name, series):
            return "Text"
    return "Categorical"


def read_uploaded_dataframe(
    filename: str,
    content: bytes,
    sheet_name: str | None = None,
) -> tuple[pd.DataFrame, list[str], str | None]:
    """Read CSV, XLSX, or XLS bytes into a DataFrame and return sheet metadata."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DatasetValidationError(
            f"Unsupported file type '{ext or 'unknown'}'. Please upload a CSV, XLSX, or XLS file."
        )

    if len(content) == 0:
        raise DatasetValidationError("The uploaded file is empty (0 bytes).")

    if len(content) > MAX_FILE_SIZE_BYTES:
        raise DatasetValidationError("File exceeds the maximum allowed size of 50 MB.")

    if ext == ".csv":
        last_error: Exception | None = None
        for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin1"):
            try:
                df = pd.read_csv(BytesIO(content), encoding=encoding)
                return df, [], None
            except UnicodeDecodeError as exc:
                last_error = exc
            except pd.errors.EmptyDataError as exc:
                raise DatasetValidationError("The CSV file contains no data or headers.") from exc
            except pd.errors.ParserError as exc:
                raise DatasetValidationError(f"Unable to parse CSV file: {exc}") from exc
            except Exception as exc:
                raise DatasetValidationError(f"Failed to read CSV file: {exc}") from exc
        raise DatasetValidationError(f"Unable to decode CSV file encoding: {last_error}")

    engine = "openpyxl" if ext == ".xlsx" else "xlrd"
    try:
        excel = pd.ExcelFile(BytesIO(content), engine=engine)
    except ImportError as exc:
        raise DatasetValidationError(
            f"Server is missing required Excel engine '{engine}' to read {ext} files."
        ) from exc
    except Exception as exc:
        raise DatasetValidationError(f"Unable to open Excel file '{filename}': {exc}") from exc

    sheets = [str(s) for s in excel.sheet_names]
    if not sheets:
        raise DatasetValidationError("The uploaded Excel workbook has no worksheets.")

    selected_sheet = sheet_name if sheet_name else sheets[0]
    if selected_sheet not in sheets:
        raise DatasetValidationError(
            f"Worksheet '{selected_sheet}' not found. Available worksheets: {', '.join(sheets)}."
        )

    try:
        df = pd.read_excel(excel, sheet_name=selected_sheet)
    except Exception as exc:
        raise DatasetValidationError(f"Failed to read worksheet '{selected_sheet}': {exc}") from exc

    return df, sheets, selected_sheet


def compute_quality_snapshot(df: pd.DataFrame) -> dict[str, Any]:
    """Calculate row, column, missing, duplicate, and overall quality score metrics."""
    row_count = int(len(df))
    column_count = int(len(df.columns))
    missing_count = int(df.isna().sum().sum())
    duplicate_count = int(df.duplicated().sum())
    total_cells = row_count * column_count
    missing_pct = round((missing_count / total_cells) * 100, 2) if total_cells > 0 else 0.0
    duplicate_pct = round((duplicate_count / row_count) * 100, 2) if row_count > 0 else 0.0
    quality_score = max(0, min(100, round(100 - ((missing_pct * 0.7) + (duplicate_pct * 0.3)))))
    return {
        "rowCount": row_count,
        "columnCount": column_count,
        "missingCount": missing_count,
        "missingPercentage": missing_pct,
        "duplicateCount": duplicate_count,
        "duplicatePercentage": duplicate_pct,
        "qualityScore": quality_score,
    }


def analyze_dataframe(
    df: pd.DataFrame,
    dataset_id: str,
    filename: str,
    uploaded_at: str,
    sheet_name: str | None = None,
    sheet_names: list[str] | None = None,
    cleaning_summary: dict[str, Any] | None = None,
    insights_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run complete Pandas/NumPy/Scikit-learn analysis and build Plotly charts on a DataFrame."""
    work_df = df.copy()
    work_df.columns = _sanitize_columns(work_df.columns)
    columns = list(work_df.columns)

    quality = compute_quality_snapshot(work_df)
    row_count = quality["rowCount"]
    column_count = quality["columnCount"]

    column_types: dict[str, str] = {}
    identifier_columns: list[str] = []
    date_columns: list[str] = []
    numeric_columns: list[str] = []
    categorical_columns: list[str] = []
    text_columns: list[str] = []
    stats_summary: list[dict[str, Any]] = []
    numerical_stats: list[dict[str, Any]] = []
    categorical_summaries: list[dict[str, Any]] = []
    missing_by_column: list[dict[str, Any]] = []
    outlier_details: list[dict[str, Any]] = []
    text_issues: list[dict[str, Any]] = []
    dtype_suggestions: list[dict[str, Any]] = []

    for col in columns:
        series = work_df[col]
        col_type = _infer_column_type(col, series)
        col_missing = int(series.isna().sum())
        col_missing_pct = round((col_missing / row_count) * 100, 2) if row_count > 0 else 0.0
        column_types[col] = col_type
        if is_identifier_column(col, series):
            identifier_columns.append(col)

        if col_missing > 0:
            missing_by_column.append(
                {
                    "column": col,
                    "missing": col_missing,
                    "percentage": col_missing_pct,
                }
            )

        if col_type == "DateTime":
            date_columns.append(col)
            if not pd.api.types.is_datetime64_any_dtype(series):
                dtype_suggestions.append(
                    {
                        "column": col,
                        "currentType": "Text",
                        "suggestedType": "DateTime",
                        "reason": "Values parse consistently as calendar dates.",
                    }
                )

        if col_type == "Numeric":
            numeric_columns.append(col)
            clean_num = pd.to_numeric(series, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
            if len(clean_num) > 0:
                mean_v = float(clean_num.mean())
                median_v = float(clean_num.median())
                mode_series = clean_num.mode()
                mode_v = float(mode_series.iloc[0]) if len(mode_series) > 0 else None
                std_v = float(clean_num.std(ddof=1)) if len(clean_num) > 1 else 0.0
                min_v = float(clean_num.min())
                max_v = float(clean_num.max())
                q1_v = float(clean_num.quantile(0.25))
                q3_v = float(clean_num.quantile(0.75))
                iqr_v = q3_v - q1_v
                lower_bound = q1_v - 1.5 * iqr_v
                upper_bound = q3_v + 1.5 * iqr_v
                outlier_count = (
                    int(((clean_num < lower_bound) | (clean_num > upper_bound)).sum())
                    if iqr_v > 0
                    else 0
                )
            else:
                mean_v = median_v = mode_v = std_v = min_v = max_v = q1_v = q3_v = lower_bound = upper_bound = None
                outlier_count = 0

            if outlier_count > 0 and lower_bound is not None and upper_bound is not None:
                outlier_details.append(
                    {
                        "column": col,
                        "outlierCount": outlier_count,
                        "percentage": round((outlier_count / len(clean_num)) * 100, 2) if len(clean_num) > 0 else 0.0,
                        "lowerBound": _serialize_cell(lower_bound),
                        "upperBound": _serialize_cell(upper_bound),
                    }
                )

            numerical_stats.append(
                {
                    "column": col,
                    "count": int(len(clean_num)),
                    "mean": _serialize_cell(mean_v),
                    "median": _serialize_cell(median_v),
                    "mode": _serialize_cell(mode_v),
                    "std": _serialize_cell(std_v),
                    "min": _serialize_cell(min_v),
                    "max": _serialize_cell(max_v),
                    "q1": _serialize_cell(q1_v),
                    "q3": _serialize_cell(q3_v),
                    "missing": col_missing,
                    "missingPercentage": col_missing_pct,
                    "outlierCount": outlier_count,
                }
            )
            stats_summary.append(
                {
                    "column": col,
                    "type": col_type,
                    "mean": _format_number(mean_v),
                    "median": _format_number(median_v),
                    "mode": _format_number(mode_v),
                    "std": _format_number(std_v),
                    "min": _format_number(min_v),
                    "max": _format_number(max_v),
                    "missing": col_missing,
                    "missingPercentage": col_missing_pct,
                    "outliers": outlier_count,
                }
            )
        else:
            if col_type == "Text":
                text_columns.append(col)
            else:
                categorical_columns.append(col)
            non_null = series.dropna()
            unique_count = int(non_null.nunique())
            value_counts = non_null.astype(str).value_counts().head(8)
            top_values = [{"value": str(k), "count": int(v)} for k, v in value_counts.items()]
            top_value = top_values[0]["value"] if top_values else None
            top_count = top_values[0]["count"] if top_values else 0

            if col_type in {"Categorical", "Text"}:
                ws_count, case_variants = _detect_inconsistent_text(series)
                if ws_count > 0 or case_variants > 0:
                    text_issues.append(
                        {
                            "column": col,
                            "whitespaceIssues": ws_count,
                            "caseVariantGroups": case_variants,
                        }
                    )
                if _is_numeric_text_series(series):
                    dtype_suggestions.append(
                        {
                            "column": col,
                            "currentType": "Text",
                            "suggestedType": "Numeric",
                            "reason": "Values contain formatted numbers stored as text.",
                        }
                    )

            categorical_summaries.append(
                {
                    "column": col,
                    "type": col_type,
                    "uniqueCount": unique_count,
                    "missing": col_missing,
                    "missingPercentage": col_missing_pct,
                    "topValue": top_value,
                    "topCount": top_count,
                    "topValues": top_values,
                }
            )
            stats_summary.append(
                {
                    "column": col,
                    "type": col_type,
                    "mean": "—",
                    "median": "—",
                    "mode": top_value if top_value is not None else "—",
                    "std": "—",
                    "min": f"{unique_count} unique" if unique_count else "—",
                    "max": top_value if top_value is not None else "—",
                    "missing": col_missing,
                    "missingPercentage": col_missing_pct,
                    "outliers": 0,
                }
            )

    missing_by_column.sort(key=lambda item: item["missing"], reverse=True)

    # Multivariate outlier summary via Scikit-learn IsolationForest (when enough numeric rows)
    multivariate_outliers: int | None = None
    if len(numeric_columns) >= 2 and row_count >= 12:
        num_df = work_df[numeric_columns].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if len(num_df) >= 12 and num_df.nunique().gt(1).sum() >= 2:
            try:
                iso = IsolationForest(contamination=0.05, random_state=42)
                preds = iso.fit_predict(num_df.values)
                multivariate_outliers = int((preds == -1).sum())
            except Exception:
                multivariate_outliers = None

    # Cleaning suggestions (non-destructive until user confirms)
    cleaning_steps: list[dict[str, str]] = []
    if quality["duplicateCount"] > 0:
        d_cnt = quality["duplicateCount"]
        cleaning_steps.append(
            {
                "id": "duplicates",
                "category": "duplicates",
                "title": f"Remove {d_cnt:,} duplicate row{'s' if d_cnt != 1 else ''}",
                "desc": f"Exact duplicates across all {column_count} columns.",
            }
        )
    for item in missing_by_column:
        col_name = item["column"]
        cnt = item["missing"]
        strategy = (
            "Impute with median value"
            if column_types.get(col_name) == "Numeric"
            else "Fill with most frequent value (mode)"
        )
        cleaning_steps.append(
            {
                "id": f"missing::{col_name}",
                "category": "missing",
                "title": f"Handle {cnt:,} missing value{'s' if cnt != 1 else ''} in {col_name}",
                "desc": f"{strategy} ({item['percentage']}% missing).",
            }
        )
    for item in text_issues:
        col_name = item["column"]
        parts = []
        if item["whitespaceIssues"] > 0:
            parts.append(f"{item['whitespaceIssues']} extra whitespace")
        if item["caseVariantGroups"] > 0:
            parts.append(f"{item['caseVariantGroups']} mixed-case group(s)")
        cleaning_steps.append(
            {
                "id": f"text::{col_name}",
                "category": "text",
                "title": f"Standardize inconsistent text in {col_name}",
                "desc": f"Trim whitespace and unify casing ({', '.join(parts)}).",
            }
        )
    for sug in dtype_suggestions:
        col_name = sug["column"]
        cleaning_steps.append(
            {
                "id": f"dtype::{col_name}::{sug['suggestedType']}",
                "category": "dtype",
                "title": f"Convert {col_name} from {sug['currentType']} to {sug['suggestedType']}",
                "desc": sug["reason"],
            }
        )
    for out in outlier_details:
        col_name = out["column"]
        cleaning_steps.append(
            {
                "id": f"outliers::{col_name}",
                "category": "outliers",
                "title": f"Cap {out['outlierCount']:,} IQR outlier{'s' if out['outlierCount'] != 1 else ''} in {col_name}",
                "desc": f"Clamp values outside [{out['lowerBound']}, {out['upperBound']}] ({out['percentage']}% of non-null rows).",
            }
        )

    # First 10 rows serialized safely for JSON
    preview_rows = [
        {col: _serialize_cell(row[col]) for col in columns}
        for _, row in work_df.head(10).iterrows()
    ]

    # Legacy-compatible structured chart data + top correlations
    charts: dict[str, Any] = {}
    top_correlations: list[dict[str, Any]] = []
    corr_matrix: dict[str, Any] | None = None

    analysis_numeric_cols = [c for c in numeric_columns if c not in set(identifier_columns)] or numeric_columns

    if analysis_numeric_cols:
        primary_num = analysis_numeric_cols[0]
        num_values = pd.to_numeric(work_df[primary_num], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if len(num_values) >= 2 and float(num_values.min()) != float(num_values.max()):
            counts, edges = np.histogram(num_values, bins=min(8, max(2, int(np.sqrt(len(num_values))))))
            charts["histogram"] = {
                "title": f"{primary_num} Distribution",
                "data": [
                    {
                        "range": f"{_format_number(float(edges[i]))}–{_format_number(float(edges[i + 1]))}",
                        "count": int(counts[i]),
                    }
                    for i in range(len(counts))
                ],
            }

    if len(analysis_numeric_cols) >= 2:
        corr_cols = analysis_numeric_cols[:8]
        corr_df = work_df[corr_cols].apply(pd.to_numeric, errors="coerce").corr().fillna(0.0)
        corr_matrix = {
            "labels": corr_cols,
            "values": [[round(float(corr_df.iloc[i, j]), 2) for j in range(len(corr_cols))] for i in range(len(corr_cols))],
        }
        charts["correlation"] = corr_matrix

        for i in range(len(corr_cols)):
            for j in range(i + 1, len(corr_cols)):
                r_val = float(corr_df.iloc[i, j])
                if math.isfinite(r_val) and abs(r_val) >= 0.35:
                    top_correlations.append(
                        {
                            "columnA": corr_cols[i],
                            "columnB": corr_cols[j],
                            "correlation": round(r_val, 3),
                        }
                    )
        top_correlations.sort(key=lambda item: abs(item["correlation"]), reverse=True)

        x_col, y_col = analysis_numeric_cols[0], analysis_numeric_cols[1]
        scatter_df = work_df[[x_col, y_col]].apply(pd.to_numeric, errors="coerce").dropna().head(120)
        if len(scatter_df) > 0:
            charts["scatter"] = {
                "title": f"{x_col} vs {y_col}",
                "xLabel": x_col,
                "yLabel": y_col,
                "data": [
                    {"x": float(r[x_col]), "y": float(r[y_col])}
                    for _, r in scatter_df.iterrows()
                    if math.isfinite(float(r[x_col])) and math.isfinite(float(r[y_col]))
                ],
            }

    # Date trend series for TrendAreaChart & summary
    date_trend_summary: dict[str, Any] | None = None
    if date_columns and analysis_numeric_cols:
        d_col = date_columns[0]
        n_col = analysis_numeric_cols[0]
        parsed_dates = pd.to_datetime(work_df[d_col], errors="coerce")
        vals = pd.to_numeric(work_df[n_col], errors="coerce").replace([np.inf, -np.inf], np.nan)
        valid = pd.DataFrame({"date": parsed_dates, "val": vals}).dropna().sort_values("date")
        if len(valid) >= 2:
            span_days = (valid["date"].max() - valid["date"].min()).days
            valid["period"] = (
                valid["date"].dt.to_period("M").astype(str)
                if span_days > 120
                else valid["date"].dt.strftime("%Y-%m-%d")
            )
            grouped = valid.groupby("period", sort=True)["val"].agg(["sum", "mean"]).reset_index().head(30)
            if len(grouped) >= 2:
                charts["trend"] = {
                    "title": f"{n_col} Over {d_col}",
                    "primaryLabel": f"Total {n_col}",
                    "secondaryLabel": f"Avg {n_col}",
                    "data": [
                        {
                            "label": str(row["period"]),
                            "value": round(float(row["sum"]), 4),
                            "secondaryValue": round(float(row["mean"]), 4),
                        }
                        for _, row in grouped.iterrows()
                    ],
                }
                first_val = float(grouped["sum"].iloc[0])
                last_val = float(grouped["sum"].iloc[-1])
                peak_idx = grouped["sum"].idxmax()
                low_idx = grouped["sum"].idxmin()
                pct_change = round(((last_val - first_val) / abs(first_val)) * 100, 1) if first_val != 0 else None
                date_trend_summary = {
                    "dateColumn": d_col,
                    "metricColumn": n_col,
                    "periodsCount": int(len(grouped)),
                    "peakPeriod": str(grouped.loc[peak_idx, "period"]),
                    "peakValue": round(float(grouped.loc[peak_idx, "sum"]), 2),
                    "lowPeriod": str(grouped.loc[low_idx, "period"]),
                    "lowValue": round(float(grouped.loc[low_idx, "sum"]), 2),
                    "changePercentage": pct_change,
                }

    non_date_cats = [c for c in categorical_columns if column_types.get(c) == "Categorical"]
    if non_date_cats:
        cat_col = non_date_cats[0]
        top_cats = work_df[cat_col].dropna().astype(str).value_counts().head(8)
        if len(top_cats) > 0:
            cat_points = [{"name": str(k), "value": int(v)} for k, v in top_cats.items()]
            charts["categoryBreakdown"] = {
                "title": f"Top {cat_col} Counts",
                "data": cat_points,
            }
            charts["distributionShare"] = {
                "title": f"{cat_col} Distribution",
                "totalLabel": f"{int(top_cats.sum()):,} rows",
                "data": cat_points[:5],
            }

    plotly_charts = generate_plotly_visualizations(
        work_df,
        column_types=column_types,
        date_columns=date_columns,
        corr_matrix=corr_matrix,
        identifier_columns=identifier_columns,
        top_correlations=top_correlations,
        missing_by_column=missing_by_column,
    )

    result: dict[str, Any] = {
        "id": dataset_id,
        "name": Path(filename).name,
        "uploadedAt": uploaded_at,
        "status": "Completed",
        "sheetName": sheet_name,
        "sheetNames": sheet_names or [],
        "rowCount": row_count,
        "columnCount": column_count,
        "missingCount": quality["missingCount"],
        "missingPercentage": quality["missingPercentage"],
        "duplicateCount": quality["duplicateCount"],
        "duplicatePercentage": quality["duplicatePercentage"],
        "qualityScore": quality["qualityScore"],
        "columns": columns,
        "columnTypes": column_types,
        "identifierColumns": identifier_columns,
        "textColumns": text_columns,
        "dateColumns": date_columns,
        "numericalStats": numerical_stats,
        "categoricalSummaries": categorical_summaries,
        "outliers": outlier_details,
        "multivariateOutliers": multivariate_outliers,
        "textIssues": text_issues,
        "dtypeSuggestions": dtype_suggestions,
        "topCorrelations": top_correlations,
        "dateTrendSummary": date_trend_summary,
        "previewRows": preview_rows,
        "statsSummary": stats_summary,
        "missingByColumn": missing_by_column,
        "cleaningSteps": cleaning_steps,
        "cleaningSummary": cleaning_summary,
        "insights": insights_payload.get("insights", []) if insights_payload else [],
        "executiveSummary": insights_payload.get("executiveSummary") if insights_payload else None,
        "insightsMode": insights_payload.get("mode") if insights_payload else None,
        "charts": charts,
        "plotlyCharts": plotly_charts,
        "suggestedQuestions": insights_payload.get("suggestedQuestions", []) if insights_payload else [],
    }
    return result


def process_dataset(
    filename: str,
    content: bytes,
    sheet_name: str | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Validate, parse, and analyze an uploaded CSV or Excel dataset."""
    df, sheet_names, selected_sheet = read_uploaded_dataframe(filename, content, sheet_name)
    if len(df.columns) == 0 or len(df) == 0:
        raise DatasetValidationError("The uploaded dataset contains no data rows or columns.")

    df.columns = _sanitize_columns(df.columns)
    dataset_id = str(uuid.uuid4())
    uploaded_at = dt.datetime.now().strftime("%b %d, %Y · %I:%M %p")
    analysis = analyze_dataframe(
        df=df,
        dataset_id=dataset_id,
        filename=filename,
        uploaded_at=uploaded_at,
        sheet_name=selected_sheet,
        sheet_names=sheet_names,
    )
    return df, analysis
