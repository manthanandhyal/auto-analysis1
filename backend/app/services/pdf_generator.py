from __future__ import annotations

import datetime as dt
import json
import re
import uuid
from pathlib import Path
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.visualization_service import render_charts_to_png

REPORTS_DIR = Path(__file__).resolve().parents[2] / "generated_reports"
REPORTS_INDEX_PATH = REPORTS_DIR / "reports_index.json"

NAVY = colors.HexColor("#1e1b4b")
PURPLE = colors.HexColor("#6d28d9")
SLATE_DARK = colors.HexColor("#1e293b")
SLATE_MUTED = colors.HexColor("#64748b")
ROW_ALT = colors.HexColor("#f8fafc")
BORDER = colors.HexColor("#cbd5e1")


class NumberedCanvas(canvas.Canvas):
    """Canvas that renders 'Page X of Y' footers and a subtle header on every page."""

    def __init__(self, *args: Any, report_title: str = "AutoInsight AI Report", **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []
        self._report_title = report_title

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(num_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, page_count: int) -> None:
        page_num = self._pageNumber
        width, height = self._pagesize
        self.saveState()

        # Header line
        self.setFont("Helvetica", 8)
        self.setFillColor(SLATE_MUTED)
        self.drawString(0.65 * inch, height - 0.45 * inch, self._report_title)
        self.drawRightString(width - 0.65 * inch, height - 0.45 * inch, "AutoInsight AI")
        self.setStrokeColor(BORDER)
        self.setLineWidth(0.5)
        self.line(0.65 * inch, height - 0.52 * inch, width - 0.65 * inch, height - 0.52 * inch)

        # Footer page number
        self.line(0.65 * inch, 0.55 * inch, width - 0.65 * inch, 0.55 * inch)
        self.drawString(0.65 * inch, 0.38 * inch, "Generated from calculated dataset analytics")
        self.drawRightString(width - 0.65 * inch, 0.38 * inch, f"Page {page_num} of {page_count}")
        self.restoreState()


def _format_bytes(num_bytes: int) -> str:
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.2f} MB"
    return f"{max(1.0, num_bytes / 1024):.1f} KB"


def _count_pdf_pages(pdf_path: Path) -> int:
    try:
        raw = pdf_path.read_bytes()
        matches = re.findall(rb"/Type\s*/Page\b", raw)
        return max(1, len(matches))
    except Exception:
        return 1


def _load_reports_index() -> list[dict[str, Any]]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    if not REPORTS_INDEX_PATH.exists():
        return []
    try:
        items = json.loads(REPORTS_INDEX_PATH.read_text(encoding="utf-8"))
        # Only return reports whose PDF files actually exist on disk
        return [item for item in items if (REPORTS_DIR / item.get("fileName", "")).exists()]
    except Exception:
        return []


def _save_reports_index(items: list[dict[str, Any]]) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_INDEX_PATH.write_text(json.dumps(items, indent=2), encoding="utf-8")


def list_generated_reports() -> list[dict[str, Any]]:
    """Return metadata for all genuinely generated PDF reports."""
    return _load_reports_index()


def get_report_file(report_id: str) -> tuple[Path, dict[str, Any]] | None:
    """Resolve a report PDF path and metadata by ID."""
    for item in _load_reports_index():
        if item.get("id") == report_id:
            path = REPORTS_DIR / item["fileName"]
            if path.exists():
                return path, item
    return None


def generate_pdf_report(df: pd.DataFrame, analysis: dict[str, Any]) -> dict[str, Any]:
    """Generate a complete multi-section PDF report with charts and tables from real analysis."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    dataset_name = str(analysis.get("name", "dataset"))
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(dataset_name).stem).strip("_") or "dataset"
    report_id = str(uuid.uuid4())
    pdf_filename = f"AutoInsight_Report_{stem}_{report_id[:8]}.pdf"
    pdf_path = REPORTS_DIR / pdf_filename
    generated_at = dt.datetime.now().strftime("%b %d, %Y · %I:%M %p")
    report_title = f"{Path(dataset_name).stem} – Analysis Report"

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=NAVY,
        spaceAfter=6,
        alignment=0,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        textColor=SLATE_MUTED,
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=PURPLE,
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextClean",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=SLATE_DARK,
        spaceAfter=6,
    )
    caption_style = ParagraphStyle(
        "CaptionClean",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        textColor=SLATE_MUTED,
        spaceAfter=10,
    )

    def _make_table(rows: list[list[Any]], col_widths: list[float] | None = None) -> Table:
        table = Table(rows, colWidths=col_widths, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 1), (-1, -1), 8),
                    ("TEXTCOLOR", (0, 1), (-1, -1), SLATE_DARK),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return table

    story: list[Any] = []
    usable_width = A4[0] - 1.3 * inch

    # 1 & 2. Report Title, Generation Date, Uploaded Dataset Filename
    story.append(Paragraph(report_title, title_style))
    sheet_info = f" · Worksheet: {analysis['sheetName']}" if analysis.get("sheetName") else ""
    story.append(
        Paragraph(
            f"<b>Dataset:</b> {dataset_name}{sheet_info} &nbsp;|&nbsp; <b>Generated:</b> {generated_at}",
            subtitle_style,
        )
    )

    # 3 & 4. Dataset Overview & Total Rows / Columns
    story.append(Paragraph("1. Dataset Overview & Dimensions", h2_style))
    row_count = int(analysis.get("rowCount", 0))
    col_count = int(analysis.get("columnCount", 0))
    missing_count = int(analysis.get("missingCount", 0))
    missing_pct = analysis.get("missingPercentage", 0)
    dup_count = int(analysis.get("duplicateCount", 0))
    dup_pct = analysis.get("duplicatePercentage", 0)
    quality_score = analysis.get("qualityScore", 100)
    date_cols = analysis.get("dateColumns", [])

    story.append(
        Paragraph(
            f"The uploaded dataset <b>{dataset_name}</b> contains <b>{row_count:,}</b> rows and "
            f"<b>{col_count}</b> columns. Detected date columns: "
            f"{', '.join(date_cols) if date_cols else 'None'}.",
            body_style,
        )
    )
    overview_rows = [
        ["Metric", "Value", "Details"],
        ["Total Rows", f"{row_count:,}", "Number of records analyzed"],
        ["Total Columns", f"{col_count:,}", "Sanitized schema columns"],
        ["Data Quality Score", f"{quality_score}%", "Composite completeness & uniqueness score"],
        ["Missing Cells", f"{missing_count:,}", f"{missing_pct}% of total cells"],
        ["Duplicate Rows", f"{dup_count:,}", f"{dup_pct}% of total rows"],
    ]
    story.append(_make_table(overview_rows, [usable_width * 0.28, usable_width * 0.22, usable_width * 0.50]))
    story.append(Spacer(1, 8))

    # 5. Data Quality Assessment
    story.append(Paragraph("2. Data Quality Assessment", h2_style))
    cleaning_summary = analysis.get("cleaningSummary")
    if cleaning_summary:
        before = cleaning_summary["before"]
        after = cleaning_summary["after"]
        story.append(
            Paragraph(
                f"User-confirmed data cleaning was applied. Quality improved from "
                f"<b>{before['qualityScore']}%</b> to <b>{after['qualityScore']}%</b> "
                f"(missing cells: {before['missingCount']:,} → {after['missingCount']:,}; "
                f"duplicates: {before['duplicateCount']:,} → {after['duplicateCount']:,}).",
                body_style,
            )
        )
    else:
        story.append(
            Paragraph(
                f"The current dataset quality score is <b>{quality_score}%</b>. "
                f"Detected {len(analysis.get('textIssues', []))} text consistency issue(s), "
                f"{len(analysis.get('dtypeSuggestions', []))} type conversion suggestion(s), and "
                f"{len(analysis.get('outliers', []))} column(s) with IQR outliers.",
                body_style,
            )
        )

    # 6. Missing Value Analysis
    story.append(Paragraph("3. Missing Value Analysis", h2_style))
    missing_cols = analysis.get("missingByColumn", [])
    if not missing_cols:
        story.append(Paragraph("No missing values were detected across any columns.", body_style))
    else:
        m_rows = [["Column", "Missing Count", "Missing Percentage"]]
        for m in missing_cols[:15]:
            m_rows.append([m["column"], f"{m['missing']:,}", f"{m['percentage']}%"])
        story.append(_make_table(m_rows, [usable_width * 0.5, usable_width * 0.25, usable_width * 0.25]))
    story.append(Spacer(1, 8))

    # 7. Duplicate Record Analysis
    story.append(Paragraph("4. Duplicate Record Analysis", h2_style))
    story.append(
        Paragraph(
            f"Exact duplicate row scan across all {col_count} columns found "
            f"<b>{dup_count:,}</b> duplicate record(s) ({dup_pct}% of dataset rows).",
            body_style,
        )
    )

    # 8. Statistical Summary
    story.append(Paragraph("5. Statistical Summary", h2_style))
    stats_summary = analysis.get("statsSummary", [])
    if not stats_summary:
        story.append(Paragraph("No column statistics available.", body_style))
    else:
        s_rows = [["Column", "Type", "Mean", "Median", "Mode", "Std Dev", "Min", "Max", "Missing"]]
        for s in stats_summary[:25]:
            s_rows.append(
                [
                    Paragraph(str(s["column"])[:24], body_style),
                    str(s["type"]),
                    str(s["mean"]),
                    str(s["median"]),
                    str(s.get("mode", "—"))[:16],
                    str(s["std"]),
                    str(s["min"])[:14],
                    str(s["max"])[:14],
                    f"{s['missing']} ({s.get('missingPercentage', 0)}%)",
                ]
            )
        widths = [
            usable_width * 0.17,
            usable_width * 0.11,
            usable_width * 0.10,
            usable_width * 0.10,
            usable_width * 0.12,
            usable_width * 0.10,
            usable_width * 0.10,
            usable_width * 0.10,
            usable_width * 0.10,
        ]
        story.append(_make_table(s_rows, widths))
    story.append(Spacer(1, 10))

    # 9. Data Visualizations and Charts
    chart_images = render_charts_to_png(df, analysis)
    story.append(Paragraph("6. Data Visualizations & Charts", h2_style))
    if not chart_images:
        story.append(Paragraph("No charts could be generated for this dataset's column structure.", body_style))
    else:
        for ch in chart_images:
            story.append(Paragraph(f"<b>{ch['title']}</b>", body_style))
            img = Image(ch["buffer"], width=usable_width * 0.92, height=usable_width * 0.46, kind="proportional")
            story.append(img)
            story.append(Paragraph(ch["caption"], caption_style))

    # 10. AI-Generated Insights
    story.append(Paragraph("7. AI-Generated Insights", h2_style))
    exec_sum = analysis.get("executiveSummary")
    if exec_sum and exec_sum.get("headline"):
        story.append(Paragraph(f"<b>Executive Summary:</b> {exec_sum['headline']}", body_style))

    insights = analysis.get("insights", [])
    if not insights:
        story.append(Paragraph("No insights were generated for this dataset.", body_style))
    else:
        for idx, ins in enumerate(insights, start=1):
            story.append(
                Paragraph(
                    f"<b>{idx}. [{ins.get('category', 'Finding')}]</b> {ins.get('title', '')}<br/>"
                    f"<font color='#475569'>{ins.get('detail', '')}</font>",
                    body_style,
                )
            )

    # 11. Important Findings & Conclusions
    story.append(Paragraph("8. Important Findings & Conclusions", h2_style))
    conclusions: list[str] = [
        f"Analyzed {row_count:,} records across {col_count} columns from '{dataset_name}' with a {quality_score}% quality score."
    ]
    top_corrs = analysis.get("topCorrelations", [])
    if top_corrs:
        c0 = top_corrs[0]
        conclusions.append(
            f"Strongest linear relationship observed between '{c0['columnA']}' and '{c0['columnB']}' (r = {c0['correlation']:.2f})."
        )
    outs = analysis.get("outliers", [])
    if outs:
        conclusions.append(
            f"Outliers were detected in {len(outs)} numeric column(s), led by '{outs[0]['column']}' ({outs[0]['outlierCount']:,} rows)."
        )
    if missing_count > 0 or dup_count > 0:
        conclusions.append(
            f"Addressing the remaining {missing_count:,} missing cells and {dup_count:,} duplicate rows is recommended before downstream modeling."
        )
    else:
        conclusions.append("The dataset contains no remaining missing cells or duplicate rows.")

    for line in conclusions:
        story.append(Paragraph(f"• {line}", body_style))

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.72 * inch,
        title=report_title,
        author="AutoInsight AI",
    )
    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: NumberedCanvas(*args, report_title=report_title, **kwargs),
    )

    size_bytes = pdf_path.stat().st_size
    pages = _count_pdf_pages(pdf_path)

    report_meta = {
        "id": report_id,
        "title": report_title,
        "dataset": dataset_name,
        "datasetId": analysis.get("id"),
        "date": generated_at,
        "pages": pages,
        "size": _format_bytes(size_bytes),
        "sizeBytes": size_bytes,
        "fileName": pdf_filename,
        "downloadUrl": f"/api/reports/{report_id}/download",
    }

    index = _load_reports_index()
    index.insert(0, report_meta)
    _save_reports_index(index)

    return report_meta
