from io import BytesIO

import pandas as pd
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/api/health", headers={"Origin": "http://localhost:8080"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers.get("access-control-allow-origin") == "http://localhost:8080"

    response2 = client.get("/health")
    assert response2.status_code == 200
    assert response2.json() == {"status": "ok"}

    preflight = client.options(
        "/api/dataset/upload",
        headers={
            "Origin": "http://localhost:8080",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-Control-Allow-Origin".lower()) == "http://localhost:8080"


def test_upload_csv_dataset():
    csv_rows = [
        "order_id,order_date,category,amount,quantity",
        "1,2026-01-01,Electronics,100.5,2",
        "2,2026-01-02,Books,25.0,1",
        "2,2026-01-02,Books,25.0,1",  # exact duplicate
        "3,2026-01-03,,50.0,3",  # missing category
        "4,2026-01-04,Clothing,,4",  # missing amount
        "5,2026-01-05,Electronics,200.0,5",
        "6,2026-01-06,Books,30.0,2",
        "7,2026-01-07,Electronics,150.0,1",
        "8,2026-01-08,Clothing,75.0,2",
        "9,2026-01-09,Books,40.0,3",
        "10,2026-01-10,Electronics,300.0,6",
        "11,2026-01-11,Books,15.0,1",
    ]
    csv_bytes = "\n".join(csv_rows).encode("utf-8")

    response = client.post(
        "/api/dataset/upload",
        files={"file": ("orders.csv", csv_bytes, "text/csv")},
    )
    assert response.status_code == 200
    data = response.json()

    assert data["name"] == "orders.csv"
    assert data["rowCount"] == 12
    assert data["columnCount"] == 5
    assert data["columns"] == ["order_id", "order_date", "category", "amount", "quantity"]
    assert data["missingCount"] == 2
    assert data["duplicateCount"] == 1
    assert "order_date" in data["dateColumns"]
    assert data["columnTypes"]["order_date"] == "DateTime"
    assert data["columnTypes"]["amount"] == "Numeric"
    assert data["columnTypes"]["category"] == "Categorical"
    assert len(data["previewRows"]) == 10
    assert data["previewRows"][3]["category"] is None
    assert data["previewRows"][4]["amount"] is None
    assert len(data["numericalStats"]) == 3
    assert any(c["column"] == "category" and c["uniqueCount"] == 3 for c in data["categoricalSummaries"])


def test_upload_xlsx_dataset_and_worksheets():
    df_sheet1 = pd.DataFrame(
        {
            "created_at": pd.to_datetime(["2026-02-01", "2026-02-02", "2026-02-02", "2026-02-03"]),
            "region": ["North", "South", "South", None],
            "revenue": [1200.0, 800.0, 800.0, float("nan")],
        }
    )
    df_sheet2 = pd.DataFrame({"metric": ["a", "b"], "score": [10, 20]})

    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_sheet1.to_excel(writer, sheet_name="Summary", index=False)
        df_sheet2.to_excel(writer, sheet_name="Metrics", index=False)
    buf.seek(0)

    response = client.post(
        "/api/dataset/upload",
        files={
            "file": (
                "sales_report.xlsx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert response.status_code == 200
    data = response.json()

    assert data["name"] == "sales_report.xlsx"
    assert data["sheetName"] == "Summary"
    assert data["sheetNames"] == ["Summary", "Metrics"]
    assert data["rowCount"] == 4
    assert data["columnCount"] == 3
    assert data["missingCount"] == 2
    assert data["duplicateCount"] == 1
    assert "created_at" in data["dateColumns"]
    assert len(data["previewRows"]) == 4
    assert data["previewRows"][0]["created_at"] == "2026-02-01"
    assert data["previewRows"][3]["region"] is None
    assert data["previewRows"][3]["revenue"] is None

    # Request second worksheet explicitly
    response2 = client.post(
        "/api/dataset/upload",
        files={
            "file": (
                "sales_report.xlsx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        data={"sheet_name": "Metrics"},
    )
    assert response2.status_code == 200
    data2 = response2.json()
    assert data2["sheetName"] == "Metrics"
    assert data2["rowCount"] == 2
    assert data2["columns"] == ["metric", "score"]


def test_reject_invalid_files():
    # Unsupported extension
    res_ext = client.post(
        "/api/dataset/upload",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert res_ext.status_code == 400
    assert "Unsupported file type" in res_ext.json()["detail"]

    # Empty file
    res_empty = client.post(
        "/api/dataset/upload",
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert res_empty.status_code == 400
    assert "empty" in res_empty.json()["detail"].lower()

    # Headers only CSV (0 data rows)
    res_no_rows = client.post(
        "/api/dataset/upload",
        files={"file": ("headers_only.csv", b"col1,col2\n", "text/csv")},
    )
    assert res_no_rows.status_code == 400
    assert "no data rows" in res_no_rows.json()["detail"].lower()

    # Corrupted XLSX
    res_corrupt = client.post(
        "/api/dataset/upload",
        files={
            "file": (
                "broken.xlsx",
                b"not-a-valid-excel-archive",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert res_corrupt.status_code == 400
    assert "Unable to open Excel file" in res_corrupt.json()["detail"]
