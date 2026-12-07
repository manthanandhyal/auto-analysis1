from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

from app.services.data_processor import compute_quality_snapshot


def _clean_currency_number(val: Any) -> float | None:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    text = re.sub(r"[\$€£₹,\s]", "", str(val))
    try:
        return float(text)
    except ValueError:
        return None


def apply_cleaning_operations(
    df: pd.DataFrame,
    step_ids: list[str],
    include_columns: list[str] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Apply user-confirmed column filtering and cleaning steps onto a copy of the DataFrame.
    Never mutates the original DataFrame. Returns (cleaned_df, before_and_after_summary).
    """
    before = compute_quality_snapshot(df)
    cleaned = df.copy()
    applied_steps: list[str] = []

    if include_columns:
        valid_cols = [col for col in df.columns if col in set(include_columns)]
        if valid_cols and len(valid_cols) < len(df.columns):
            cleaned = cleaned[valid_cols]
            applied_steps.append(f"Filtered columns ({len(valid_cols)} of {len(df.columns)} kept)")

    for step_id in step_ids:
        if step_id.startswith("dtype::"):
            parts = step_id.split("::", 2)
            if len(parts) == 3:
                _, col, target_type = parts
                if col in cleaned.columns:
                    if target_type == "Numeric":
                        cleaned[col] = cleaned[col].apply(_clean_currency_number)
                        applied_steps.append(f"Converted '{col}' to Numeric")
                    elif target_type == "DateTime":
                        cleaned[col] = pd.to_datetime(cleaned[col], errors="coerce", format="mixed")
                        applied_steps.append(f"Converted '{col}' to DateTime")

    for step_id in step_ids:
        if step_id.startswith("text::"):
            col = step_id.split("::", 1)[1]
            if col in cleaned.columns:
                mask = cleaned[col].notna()
                stripped = cleaned.loc[mask, col].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
                canon_map: dict[str, str] = {}
                for norm_val, group in stripped.groupby(stripped.str.lower()):
                    if norm_val:
                        canon_map[str(norm_val)] = str(group.mode().iloc[0])
                cleaned.loc[mask, col] = stripped.apply(lambda v: canon_map.get(v.lower(), v) if v else v)
                applied_steps.append(f"Standardized text casing & spacing in '{col}'")

    for step_id in step_ids:
        if step_id.startswith("missing::"):
            col = step_id.split("::", 1)[1]
            if col in cleaned.columns and cleaned[col].isna().any():
                if pd.api.types.is_numeric_dtype(cleaned[col]) and not pd.api.types.is_bool_dtype(cleaned[col]):
                    non_null = pd.to_numeric(cleaned[col], errors="coerce").dropna()
                    fill_val = float(non_null.median()) if len(non_null) > 0 else 0.0
                    cleaned[col] = cleaned[col].fillna(fill_val)
                    applied_steps.append(f"Imputed missing values in '{col}' with median ({fill_val:g})")
                else:
                    non_null = cleaned[col].dropna()
                    fill_val = non_null.mode().iloc[0] if len(non_null) > 0 else "Unknown"
                    cleaned[col] = cleaned[col].fillna(fill_val)
                    applied_steps.append(f"Filled missing values in '{col}' with mode ('{fill_val}')")

    for step_id in step_ids:
        if step_id.startswith("outliers::"):
            col = step_id.split("::", 1)[1]
            if col in cleaned.columns and pd.api.types.is_numeric_dtype(cleaned[col]):
                series = pd.to_numeric(cleaned[col], errors="coerce")
                clean_num = series.dropna()
                if len(clean_num) > 0:
                    q1 = float(clean_num.quantile(0.25))
                    q3 = float(clean_num.quantile(0.75))
                    iqr = q3 - q1
                    if iqr > 0:
                        lower = q1 - 1.5 * iqr
                        upper = q3 + 1.5 * iqr
                        cleaned[col] = series.clip(lower=lower, upper=upper)
                        applied_steps.append(f"Capped IQR outliers in '{col}' to [{lower:.2f}, {upper:.2f}]")

    if "duplicates" in step_ids:
        before_rows = len(cleaned)
        cleaned = cleaned.drop_duplicates().reset_index(drop=True)
        removed = before_rows - len(cleaned)
        applied_steps.append(f"Removed {removed:,} duplicate row{'s' if removed != 1 else ''}")

    after = compute_quality_snapshot(cleaned)
    summary = {
        "before": before,
        "after": after,
        "appliedSteps": applied_steps,
        "missingFixedDelta": max(0, before["missingCount"] - after["missingCount"]),
        "duplicatesRemoved": max(0, before["duplicateCount"] - after["duplicateCount"]),
    }
    return cleaned, summary
