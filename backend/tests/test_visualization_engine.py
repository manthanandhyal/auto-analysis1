from io import BytesIO

import pandas as pd
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_excludes_id_columns_and_generates_missing_chart():
    rows = [
        "order_id,order_date,product,revenue,profit,rating",
        "ORD-101,2026-01-01,Laptop,1200,300,4.5",
        "ORD-102,2026-01-02,Mobile,800,200,4.2",
        "ORD-103,2026-01-03,Laptop,1500,410,",  # missing rating
        "ORD-104,2026-01-04,Tablet,600,140,4.0",
        "ORD-105,2026-01-05,Mobile,900,230,4.6",
        "ORD-106,2026-01-06,Laptop,1800,520,4.8",
    ]
    res = client.post(
        "/api/dataset/upload",
        files={"file": ("sales_smart.csv", "\n".join(rows).encode("utf-8"), "text/csv")},
    )
    assert res.status_code == 200
    data = res.json()

    assert "order_id" in data["identifierColumns"]
    assert data["columnTypes"]["order_id"] == "Text"

    charts = data["plotlyCharts"]
    chart_types = {c["type"] for c in charts}
    assert {"line", "bar", "pie", "histogram", "scatter", "box", "heatmap", "missing"}.issubset(chart_types)

    # Confirm order_id is never selected for bar, pie, scatter, or histogram
    for c in charts:
        if c["type"] in {"bar", "pie", "histogram", "scatter"}:
            assert "order_id" not in c["title"].lower()


def test_categorical_only_dataset_skips_numeric_charts():
    df = pd.DataFrame(
        {
            "department": ["Sales", "Engineering", "Sales", "HR", "Engineering", "Sales"],
            "location": ["Remote", "Hybrid", "Remote", "Onsite", "Hybrid", "Remote"],
        }
    )
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    buf.seek(0)

    res = client.post(
        "/api/dataset/upload",
        files={"file": ("cats_only.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert res.status_code == 200
    charts = res.json()["plotlyCharts"]
    chart_types = {c["type"] for c in charts}
    assert "bar" in chart_types
    assert "pie" in chart_types
    assert "histogram" not in chart_types
    assert "scatter" not in chart_types
    assert "heatmap" not in chart_types
    assert "missing" not in chart_types


def test_numeric_only_dataset_skips_categorical_and_date_charts():
    csv_bytes = (
        "height,weight,age\n"
        "170,65,25\n"
        "180,78,32\n"
        "165,58,22\n"
        "175,72,29\n"
        "185,84,36\n"
    ).encode("utf-8")

    res = client.post(
        "/api/dataset/upload",
        files={"file": ("numeric_only.csv", csv_bytes, "text/csv")},
    )
    assert res.status_code == 200
    charts = res.json()["plotlyCharts"]
    chart_types = {c["type"] for c in charts}
    assert {"histogram", "scatter", "box", "heatmap"}.issubset(chart_types)
    assert "bar" not in chart_types
    assert "pie" not in chart_types
    assert "line" not in chart_types
