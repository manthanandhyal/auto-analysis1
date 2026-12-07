import base64
import importlib.util
import json
from pathlib import Path

from fastapi.testclient import TestClient

# Verify Vercel's root api/index.py entrypoint loads the FastAPI app cleanly
API_INDEX_PATH = Path(__file__).resolve().parents[2] / "api" / "index.py"
spec = importlib.util.spec_from_file_location("vercel_api_index", API_INDEX_PATH)
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

vercel_client = TestClient(mod.app)


def test_vercel_entrypoint_health():
    res = vercel_client.get("/api/health", headers={"Origin": "https://auto-analysis1.vercel.app"})
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
    assert res.headers.get("access-control-allow-origin") == "https://auto-analysis1.vercel.app"


def test_stateless_clean_ask_and_pdf_generation():
    csv_bytes = (
        "date,region,sales,notes\n"
        "2026-01-01,North,100,ok\n"
        "2026-01-02,South,200,good\n"
        "2026-01-02,South,200,good\n"
        "2026-01-03,,150,missing region\n"
    ).encode("utf-8")

    # 1. Upload via Vercel entrypoint
    up_res = vercel_client.post(
        "/api/dataset/upload",
        files={"file": ("serverless.csv", csv_bytes, "text/csv")},
    )
    assert up_res.status_code == 200
    analysis = up_res.json()

    # 2. Stateless clean with column filtering (drop 'notes')
    step_ids = [s["id"] for s in analysis["cleaningSteps"]]
    clean_res = vercel_client.post(
        "/api/dataset/clean",
        files={"file": ("serverless.csv", csv_bytes, "text/csv")},
        data={
            "step_ids": json.dumps(step_ids),
            "include_columns": json.dumps(["date", "region", "sales"]),
            "dataset_id": analysis["id"],
        },
    )
    assert clean_res.status_code == 200
    cleaned = clean_res.json()
    assert cleaned["columns"] == ["date", "region", "sales"]
    assert cleaned["rowCount"] == 3
    assert cleaned["missingCount"] == 0
    assert cleaned["duplicateCount"] == 0

    # 3. Stateless Ask endpoint (using analysis context directly)
    ask_res = vercel_client.post(
        "/api/dataset/ask",
        json={"question": "What are the stats for sales?", "analysis": cleaned},
    )
    assert ask_res.status_code == 200
    assert "sales" in ask_res.json()["answer"].lower()

    # 4. Stateless PDF report generation returning pdfBase64 even for unknown cold dataset_id
    pdf_res = vercel_client.post(
        "/api/reports/generate",
        json={"dataset_id": "cold-instance-id", "analysis": cleaned},
    )
    assert pdf_res.status_code == 200
    meta = pdf_res.json()
    assert meta["pdfBase64"]
    raw_pdf = base64.b64decode(meta["pdfBase64"])
    assert raw_pdf.startswith(b"%PDF-")
    assert len(raw_pdf) == meta["sizeBytes"]
