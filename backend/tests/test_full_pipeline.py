from io import BytesIO
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from app.main import app
from app.services import pdf_generator

client = TestClient(app)


def test_full_csv_analysis_cleaning_ai_and_pdf(tmp_path: Path, monkeypatch):
    # Isolate generated reports into temp dir for test hygiene
    monkeypatch.setattr(pdf_generator, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(pdf_generator, "REPORTS_INDEX_PATH", tmp_path / "reports_index.json")

    csv_rows = [
        "order_date,region,sales,units",
        "2026-01-01, North ,100,2",
        "2026-01-02,north,120,3",
        "2026-01-02,north,120,3",  # exact duplicate
        "2026-01-03,South,140,4",
        "2026-01-04,,160,5",  # missing region
        "2026-01-05,South,180,5",
        "2026-01-06,North,200,6",
        "2026-01-07,South,210,6",
        "2026-01-08,North,220,7",
        "2026-01-09,South,230,7",
        "2026-01-10,North,240,8",
        "2026-01-11,South,250,8",
        "2026-01-12,North,9900,9",  # extreme outlier in sales
    ]
    csv_bytes = "\n".join(csv_rows).encode("utf-8")

    # 1. Upload & automated analysis
    upload_res = client.post(
        "/api/dataset/upload",
        files={"file": ("sales_full.csv", csv_bytes, "text/csv")},
    )
    assert upload_res.status_code == 200
    data = upload_res.json()
    dataset_id = data["id"]

    assert data["rowCount"] == 13
    assert data["columnCount"] == 4
    assert data["missingCount"] == 1
    assert data["duplicateCount"] == 1
    assert "order_date" in data["dateColumns"]
    assert len(data["previewRows"]) == 10
    assert any(s["column"] == "sales" and s["mode"] is not None for s in data["numericalStats"])
    assert any(o["column"] == "sales" and o["outlierCount"] >= 1 for o in data["outliers"])
    assert any(t["column"] == "region" for t in data["textIssues"])
    assert len(data["plotlyCharts"]) >= 5
    assert any(ch["type"] == "box" for ch in data["plotlyCharts"])
    assert any(ch["type"] == "heatmap" for ch in data["plotlyCharts"])
    assert len(data["insights"]) >= 3
    assert data["executiveSummary"]["headline"]

    # 2. Ask endpoint
    ask_res = client.post(f"/api/dataset/{dataset_id}/ask", json={"question": "What are the stats for sales?"})
    assert ask_res.status_code == 200
    assert "sales" in ask_res.json()["answer"].lower()

    # 3. User-confirmed cleaning (text + missing + duplicates)
    step_ids = [s["id"] for s in data["cleaningSteps"] if s["category"] in {"text", "missing", "duplicates"}]
    assert len(step_ids) >= 3
    clean_res = client.post(f"/api/dataset/{dataset_id}/clean", json={"step_ids": step_ids})
    assert clean_res.status_code == 200
    cleaned = clean_res.json()

    assert cleaned["cleaningSummary"] is not None
    assert cleaned["cleaningSummary"]["before"]["rowCount"] == 13
    assert cleaned["cleaningSummary"]["after"]["rowCount"] == 12
    assert cleaned["cleaningSummary"]["after"]["missingCount"] == 0
    assert cleaned["cleaningSummary"]["after"]["duplicateCount"] == 0
    assert cleaned["cleaningSummary"]["after"]["qualityScore"] >= cleaned["cleaningSummary"]["before"]["qualityScore"]

    # 4. Reset to original untouched upload
    reset_res = client.post(f"/api/dataset/{dataset_id}/clean/reset")
    assert reset_res.status_code == 200
    assert reset_res.json()["rowCount"] == 13
    assert reset_res.json()["cleaningSummary"] is None

    # Re-apply cleaning before PDF generation
    client.post(f"/api/dataset/{dataset_id}/clean", json={"step_ids": step_ids})

    # 5. Generate PDF report and download
    gen_res = client.post("/api/reports/generate", json={"dataset_id": dataset_id})
    assert gen_res.status_code == 200
    report_meta = gen_res.json()
    assert report_meta["dataset"] == "sales_full.csv"
    assert report_meta["sizeBytes"] > 5000
    assert report_meta["pages"] >= 1

    list_res = client.get("/api/reports")
    assert list_res.status_code == 200
    assert any(r["id"] == report_meta["id"] for r in list_res.json()["reports"])

    dl_res = client.get(f"/api/reports/{report_meta['id']}/download")
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"].startswith("application/pdf")
    assert dl_res.content.startswith(b"%PDF-")
    assert len(dl_res.content) == report_meta["sizeBytes"]


def test_xlsx_pipeline_and_pdf(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(pdf_generator, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(pdf_generator, "REPORTS_INDEX_PATH", tmp_path / "reports_index.json")

    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-03-01", "2026-03-02", "2026-03-03", "2026-03-04"]),
            "department": ["Sales", "Engineering", "Sales", "Marketing"],
            "spend": [1000.0, 2500.0, 1200.0, 900.0],
            "leads": [20, 50, 24, 18],
        }
    )
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Q1", index=False)
    buf.seek(0)

    res = client.post(
        "/api/dataset/upload",
        files={"file": ("q1_budget.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["sheetName"] == "Q1"
    assert payload["rowCount"] == 4
    assert payload["columnCount"] == 4
    assert any(ch["type"] == "scatter" for ch in payload["plotlyCharts"])

    pdf_res = client.post("/api/reports/generate", json={"dataset_id": payload["id"]})
    assert pdf_res.status_code == 200
    dl = client.get(f"/api/reports/{pdf_res.json()['id']}/download")
    assert dl.status_code == 200
    assert dl.content.startswith(b"%PDF-")
