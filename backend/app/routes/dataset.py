from __future__ import annotations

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
)
from app.services.dataset_store import StoredDataset, dataset_store

router = APIRouter(prefix="/api/dataset", tags=["dataset"])


class CleanDatasetRequest(BaseModel):
    step_ids: list[str] = Field(default_factory=list)


class AskQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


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

    insights_payload = generate_dataset_insights(analysis)
    analysis["insights"] = insights_payload["insights"]
    analysis["executiveSummary"] = insights_payload["executiveSummary"]
    analysis["insightsMode"] = insights_payload["mode"]
    analysis["suggestedQuestions"] = insights_payload["suggestedQuestions"]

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


@router.get("/{dataset_id}")
async def get_dataset_analysis(dataset_id: str):
    """Retrieve the latest analysis for an uploaded dataset."""
    entry = dataset_store.get(dataset_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Dataset not found. Please re-upload your file.")
    return entry.latest_analysis


@router.post("/{dataset_id}/clean")
async def clean_dataset(dataset_id: str, payload: CleanDatasetRequest):
    """Apply user-confirmed cleaning steps on a working copy and re-run analysis."""
    entry = dataset_store.get(dataset_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Dataset not found. Please re-upload your file.")

    if not payload.step_ids:
        raise HTTPException(status_code=400, detail="Please select at least one cleaning operation to apply.")

    try:
        cleaned_df, cleaning_summary = apply_cleaning_operations(entry.current_df, payload.step_ids)
        if len(cleaned_df) == 0:
            raise HTTPException(status_code=400, detail="Cleaning removed all rows; operation aborted.")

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
        insights_payload = generate_dataset_insights(updated_analysis)
        updated_analysis["insights"] = insights_payload["insights"]
        updated_analysis["executiveSummary"] = insights_payload["executiveSummary"]
        updated_analysis["insightsMode"] = insights_payload["mode"]
        updated_analysis["suggestedQuestions"] = insights_payload["suggestedQuestions"]
        entry.latest_analysis = updated_analysis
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
    insights_payload = generate_dataset_insights(restored)
    restored["insights"] = insights_payload["insights"]
    restored["executiveSummary"] = insights_payload["executiveSummary"]
    restored["insightsMode"] = insights_payload["mode"]
    restored["suggestedQuestions"] = insights_payload["suggestedQuestions"]
    entry.latest_analysis = restored
    return restored


@router.post("/{dataset_id}/ask")
async def ask_dataset(dataset_id: str, payload: AskQuestionRequest):
    """Answer a natural-language question grounded in the dataset's calculated metrics."""
    entry = dataset_store.get(dataset_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Dataset not found. Please re-upload your file.")

    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        return answer_dataset_question(entry.current_df, entry.latest_analysis, question)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unable to answer question: {exc}") from exc
