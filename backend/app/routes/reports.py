from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.services.dataset_store import dataset_store
from app.services.pdf_generator import generate_pdf_report, get_report_file, list_generated_reports

router = APIRouter(prefix="/api/reports", tags=["reports"])


class GenerateReportRequest(BaseModel):
    dataset_id: str
    analysis: dict[str, Any] | None = None


@router.get("")
async def get_reports():
    """List all genuinely generated PDF reports available in current storage."""
    return {"reports": list_generated_reports()}


@router.post("/generate")
async def create_report(payload: GenerateReportRequest):
    """
    Generate a PDF report from the active dataset's actual analysis results.
    Supports both warm stateful store and stateless serverless fallback via `analysis`.
    """
    entry = dataset_store.get(payload.dataset_id)
    if entry:
        df_ref = entry.current_df
        analysis_ref = entry.latest_analysis
    elif payload.analysis:
        df_ref = None
        analysis_ref = payload.analysis
    else:
        raise HTTPException(status_code=404, detail="Dataset not found. Please upload a dataset first.")

    try:
        report_meta = generate_pdf_report(df_ref, analysis_ref, include_base64=True)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to generate PDF report: {exc}") from exc

    return report_meta


@router.get("/{report_id}/download")
async def download_report(report_id: str):
    """Download a generated PDF report file when present in local/ephemeral storage."""
    resolved = get_report_file(report_id)
    if not resolved:
        raise HTTPException(status_code=404, detail="Report PDF not found in ephemeral storage.")

    pdf_path, meta = resolved
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=meta["fileName"],
    )
