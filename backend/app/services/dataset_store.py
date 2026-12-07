from __future__ import annotations

import pickle
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

TMP_DATASETS_DIR = Path(tempfile.gettempdir()) / "autoinsight_datasets"


@dataclass
class StoredDataset:
    """Dataset entry keeping immutable original upload and working copy."""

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
    """In-memory + ephemeral /tmp store for warm serverless container reuse."""

    def __init__(self) -> None:
        self._datasets: dict[str, StoredDataset] = {}

    def _entry_path(self, dataset_id: str) -> Path:
        safe_id = "".join(ch for ch in dataset_id if ch.isalnum() or ch in {"-", "_"})
        return TMP_DATASETS_DIR / f"{safe_id}.pkl"

    def save(self, entry: StoredDataset) -> None:
        self._datasets[entry.dataset_id] = entry
        try:
            TMP_DATASETS_DIR.mkdir(parents=True, exist_ok=True)
            with self._entry_path(entry.dataset_id).open("wb") as fh:
                pickle.dump(entry, fh)
        except Exception:
            pass

    def get(self, dataset_id: str) -> StoredDataset | None:
        if dataset_id in self._datasets:
            return self._datasets[dataset_id]
        path = self._entry_path(dataset_id)
        if path.exists():
            try:
                with path.open("rb") as fh:
                    entry = pickle.load(fh)
                if isinstance(entry, StoredDataset):
                    self._datasets[dataset_id] = entry
                    return entry
            except Exception:
                return None
        return None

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
