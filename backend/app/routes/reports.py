from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.services.dataset_store import dataset_store
from app.services.pdf_generator import generate_pdf_report, get_report_file, list_generated_reports

router = APIRouter(prefix="/api/reports", tags=["reports"])


class GenerateReportRequest(BaseModel):
    dataset_id: str


@router.get("")
async def get_reports():
    """List all genuinely generated PDF reports."""
    return {"reports": list_generated_reports()}


@router.post("/generate")
async def create_report(payload: GenerateReportRequest):
    """Generate a PDF report from the active dataset's actual analysis results."""
    entry = dataset_store.get(payload.dataset_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Dataset not found. Please upload a dataset first.")

    try:
        report_meta = generate_pdf_report(entry.current_df, entry.latest_analysis)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to generate PDF report: {exc}") from exc

    return report_meta


@router.get("/{report_id}/download")
async def download_report(report_id: str):
    """Download a generated PDF report file."""
    resolved = get_report_file(report_id)
    if not resolved:
        raise HTTPException(status_code=404, detail="Report PDF not found.")

    pdf_path, meta = resolved
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=meta["fileName"],
    )
