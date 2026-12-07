from __future__ import annotations

import datetime as dt
import json
import uuid
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.services.ai_service import answer_dataset_question, generate_dataset_insights
from app.services.cleaning_service import apply_cleaning_operations
from app.services.data_processor import (
    MAX_FILE_SIZE_BYTES,
    DatasetValidationError,
    analyze_dataframe,
    compute_quality_snapshot,
    process_dataset,
    read_uploaded_dataframe,
)
from app.services.dataset_store import StoredDataset, dataset_store

router = APIRouter(prefix="/api/dataset", tags=["dataset"])


class CleanDatasetRequest(BaseModel):
    step_ids: list[str] = Field(default_factory=list)
    include_columns: list[str] | None = None


class AskQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    analysis: dict[str, Any] | None = None


def _attach_insights(analysis: dict[str, Any]) -> dict[str, Any]:
    insights_payload = generate_dataset_insights(analysis)
    analysis["insights"] = insights_payload["insights"]
    analysis["executiveSummary"] = insights_payload["executiveSummary"]
    analysis["insightsMode"] = insights_payload["mode"]
    analysis["suggestedQuestions"] = insights_payload["suggestedQuestions"]
    return analysis


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    sheet_name: str | None = Form(default=None),
):
    """Upload a CSV, XLSX, or XLS dataset, analyze it, generate insights, and store it."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file name was provided.")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Uploaded file exceeds the 50 MB size limit.",
        )

    try:
        df, analysis = process_dataset(
            filename=file.filename,
            content=content,
            sheet_name=sheet_name,
        )
    except DatasetValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error while processing dataset: {exc}",
        ) from exc

    _attach_insights(analysis)

    entry = StoredDataset(
        dataset_id=analysis["id"],
        filename=analysis["name"],
        uploaded_at=analysis["uploadedAt"],
        sheet_name=analysis.get("sheetName"),
        sheet_names=analysis.get("sheetNames", []),
        original_df=df.copy(),
        current_df=df.copy(),
        baseline_quality=compute_quality_snapshot(df),
        latest_analysis=analysis,
    )
    dataset_store.save(entry)
    return analysis


@router.post("/clean")
async def clean_dataset_stateless(
    file: UploadFile = File(...),
    step_ids: str = Form(default="[]"),
    include_columns: str | None = Form(default=None),
    sheet_name: str | None = Form(default=None),
    dataset_id: str | None = Form(default=None),
):
    """Stateless cleaning endpoint compatible with multi-instance Vercel serverless functions."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file name was provided.")

    try:
        parsed_steps = json.loads(step_ids) if step_ids else []
        if not isinstance(parsed_steps, list):
            raise ValueError("step_ids must be a JSON list.")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid step_ids payload: {exc}") from exc

    parsed_cols: list[str] | None = None
    if include_columns:
        try:
            raw_cols = json.loads(include_columns)
            if isinstance(raw_cols, list):
                parsed_cols = [str(c) for c in raw_cols]
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid include_columns payload: {exc}") from exc

    if not parsed_steps and not parsed_cols:
        raise HTTPException(status_code=400, detail="Please select at least one cleaning operation or column filter.")

    content = await file.read()
    try:
        df, sheet_names, selected_sheet = read_uploaded_dataframe(file.filename, content, sheet_name)
        cleaned_df, cleaning_summary = apply_cleaning_operations(df, [str(s) for s in parsed_steps], parsed_cols)
        if len(cleaned_df) == 0 or len(cleaned_df.columns) == 0:
            raise HTTPException(status_code=400, detail="Cleaning removed all rows or columns; operation aborted.")

        ds_id = dataset_id or str(uuid.uuid4())
        uploaded_at = dt.datetime.now().strftime("%b %d, %Y · %I:%M %p")
        updated = analyze_dataframe(
            df=cleaned_df,
            dataset_id=ds_id,
            filename=file.filename,
            uploaded_at=uploaded_at,
            sheet_name=selected_sheet,
            sheet_names=sheet_names,
            cleaning_summary=cleaning_summary,
        )
        _attach_insights(updated)

        entry = StoredDataset(
            dataset_id=ds_id,
            filename=updated["name"],
            uploaded_at=uploaded_at,
            sheet_name=selected_sheet,
            sheet_names=sheet_names,
            original_df=df.copy(),
            current_df=cleaned_df.copy(),
            baseline_quality=compute_quality_snapshot(df),
            latest_analysis=updated,
            last_cleaning_summary=cleaning_summary,
            total_missing_fixed=int(cleaning_summary.get("missingFixedDelta", 0)),
        )
        dataset_store.save(entry)
        return updated
    except DatasetValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to clean dataset: {exc}") from exc


@router.get("/{dataset_id}")
async def get_dataset_analysis(dataset_id: str):
    """Retrieve the latest analysis for an uploaded dataset."""
    entry = dataset_store.get(dataset_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Dataset not found. Please re-upload your file.")
    return entry.latest_analysis


@router.post("/{dataset_id}/clean")
async def clean_dataset(dataset_id: str, payload: CleanDatasetRequest):
    """Apply user-confirmed cleaning steps and column filters on a working copy."""
    entry = dataset_store.get(dataset_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Dataset not found. Please re-upload your file.")

    if not payload.step_ids and not payload.include_columns:
        raise HTTPException(status_code=400, detail="Please select at least one cleaning operation to apply.")

    try:
        cleaned_df, cleaning_summary = apply_cleaning_operations(
            entry.current_df,
            payload.step_ids,
            payload.include_columns,
        )
        if len(cleaned_df) == 0 or len(cleaned_df.columns) == 0:
            raise HTTPException(status_code=400, detail="Cleaning removed all rows or columns; operation aborted.")

        entry.current_df = cleaned_df
        entry.last_cleaning_summary = cleaning_summary
        entry.total_missing_fixed += int(cleaning_summary.get("missingFixedDelta", 0))

        updated_analysis = analyze_dataframe(
            df=cleaned_df,
            dataset_id=entry.dataset_id,
            filename=entry.filename,
            uploaded_at=entry.uploaded_at,
            sheet_name=entry.sheet_name,
            sheet_names=entry.sheet_names,
            cleaning_summary=cleaning_summary,
        )
        _attach_insights(updated_analysis)
        entry.latest_analysis = updated_analysis
        dataset_store.save(entry)
        return updated_analysis
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to clean dataset: {exc}") from exc


@router.post("/{dataset_id}/clean/reset")
async def reset_dataset_cleaning(dataset_id: str):
    """Restore the working dataset back to the untouched original upload."""
    entry = dataset_store.get(dataset_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Dataset not found. Please re-upload your file.")

    entry.current_df = entry.original_df.copy()
    entry.last_cleaning_summary = None
    restored = analyze_dataframe(
        df=entry.current_df,
        dataset_id=entry.dataset_id,
        filename=entry.filename,
        uploaded_at=entry.uploaded_at,
        sheet_name=entry.sheet_name,
        sheet_names=entry.sheet_names,
    )
    _attach_insights(restored)
    entry.latest_analysis = restored
    dataset_store.save(entry)
    return restored


@router.post("/ask")
async def ask_dataset_stateless(payload: AskQuestionRequest):
    """Answer a question statelessly using calculated dataset analysis context."""
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    if not payload.analysis:
        raise HTTPException(status_code=400, detail="Dataset analysis context is required.")
    try:
        return answer_dataset_question(None, payload.analysis, question)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unable to answer question: {exc}") from exc


@router.post("/{dataset_id}/ask")
async def ask_dataset(dataset_id: str, payload: AskQuestionRequest):
    """Answer a natural-language question grounded in the dataset's calculated metrics."""
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    entry = dataset_store.get(dataset_id)
    if entry:
        df_ref = entry.current_df
        analysis_ref = entry.latest_analysis
    elif payload.analysis:
        df_ref = None
        analysis_ref = payload.analysis
    else:
        raise HTTPException(status_code=404, detail="Dataset not found. Please re-upload your file.")

    try:
        return answer_dataset_question(df_ref, analysis_ref, question)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unable to answer question: {exc}") from exc
