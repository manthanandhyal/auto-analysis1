from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass
class StoredDataset:
    """In-memory store entry keeping the immutable original upload and working copy."""

    dataset_id: str
    filename: str
    uploaded_at: str
    sheet_name: str | None
    sheet_names: list[str]
    original_df: pd.DataFrame
    current_df: pd.DataFrame
    baseline_quality: dict[str, Any]
    latest_analysis: dict[str, Any]
    last_cleaning_summary: dict[str, Any] | None = None
    total_missing_fixed: int = 0
    history: list[dict[str, Any]] = field(default_factory=list)


class DatasetStore:
    """Thread-safe-enough single-process store for uploaded datasets."""

    def __init__(self) -> None:
        self._datasets: dict[str, StoredDataset] = {}

    def save(self, entry: StoredDataset) -> None:
        self._datasets[entry.dataset_id] = entry

    def get(self, dataset_id: str) -> StoredDataset | None:
        return self._datasets.get(dataset_id)

    def list_summaries(self) -> list[dict[str, Any]]:
        return [
            {
                "id": entry.dataset_id,
                "name": entry.filename,
                "rows": int(len(entry.current_df)),
                "cols": int(len(entry.current_df.columns)),
                "uploadedAt": entry.uploaded_at,
                "status": entry.latest_analysis.get("status", "Completed"),
            }
            for entry in reversed(list(self._datasets.values()))
        ]


dataset_store = DatasetStore()
