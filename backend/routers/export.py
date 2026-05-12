"""
routers/export.py — Export endpoints.
Mounted at /api/export in main.py.
"""
import csv
import io
import os
import json

from fastapi import APIRouter, HTTPException, Path
from fastapi.responses import StreamingResponse, Response

from data_loader import get_store
from services.pdf_generator import generate_steering_report, generate_executive_summary
from services.pptx_generator import generate_executive_pptx
from services.analytics import compute_eac, compute_health_score, get_all_months
from services.scenario_store import get_scenario

router = APIRouter()


def _excel_export(store) -> bytes:
    """Generate a simple Excel summary."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Summary"

        # Header
        headers = ["RU ID", "Name", "Phase", "Budget", "EAC", "Variance", "Variance %", "Health"]
        for c, h in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=c, value=h)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="2E75B6")

        for row_idx, ru_id in enumerate(store.ru_ids, start=2):
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            eac = compute_eac(ru_id, store)
            health = compute_health_score(ru_id, store)
            var = ru.total_budget - eac
            var_pct = (var / ru.total_budget * 100) if ru.total_budget else 0

            ws.cell(row=row_idx, column=1, value=ru_id)
            ws.cell(row=row_idx, column=2, value=ru.name)
            ws.cell(row=row_idx, column=3, value=ru.phase)
            ws.cell(row=row_idx, column=4, value=round(ru.total_budget, 0)).number_format = '$#,##0'
            ws.cell(row=row_idx, column=5, value=round(eac, 0)).number_format = '$#,##0'
            ws.cell(row=row_idx, column=6, value=round(var, 0)).number_format = '$#,##0'
            ws.cell(row=row_idx, column=7, value=round(var_pct, 1))
            ws.cell(row=row_idx, column=8, value=f"{health['score']:.0f} ({health['status'].upper()})")

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
    except Exception as e:
        raise RuntimeError(f"Excel export failed: {e}")


@router.get("/steering-report")
async def steering_report():
    """Generate PDF steering committee report."""
    try:
        store = get_store()
        pdf_bytes = generate_steering_report(store)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=steering_report.pdf"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary")
async def export_summary():
    """Export summary as Excel."""
    try:
        store = get_store()
        excel_bytes = _excel_export(store)
        return Response(
            content=excel_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=summary_export.xlsx"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/executive-summary")
async def executive_summary_pdf():
    """Generate simplified executive summary PDF."""
    try:
        store = get_store()
        pdf_bytes = generate_executive_summary(store)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=executive_summary.pdf"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/executive-pptx")
async def executive_pptx():
    """Generate PowerPoint executive presentation."""
    try:
        store = get_store()
        pptx_bytes = generate_executive_pptx(store)
        return Response(
            content=pptx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            headers={"Content-Disposition": "attachment; filename=executive_presentation.pptx"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scenario/{scenario_id}")
async def export_scenario(scenario_id: str = Path(...)):
    """Export a scenario as PDF."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
        from reportlab.lib.styles import getSampleStyleSheet

        scenario = get_scenario(scenario_id)
        if not scenario:
            raise HTTPException(status_code=404, detail="Scenario not found")

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2*cm, rightMargin=2*cm,
                                 topMargin=2*cm, bottomMargin=2*cm)
        styles = getSampleStyleSheet()
        story = []

        story.append(Paragraph(f"Scenario Export: {scenario.get('name', 'Unnamed')}", styles["Title"]))
        story.append(Paragraph(f"RU: {scenario.get('ru_id', '')}", styles["Normal"]))
        story.append(Paragraph(f"Description: {scenario.get('description', '')}", styles["Normal"]))
        story.append(Spacer(1, 0.5*cm))

        calc = scenario.get("calculated", {})
        if calc:
            kpi_data = [
                ["Metric", "Value"],
                ["EAC Before", f"${calc.get('eac_before', 0):,.0f}"],
                ["EAC After", f"${calc.get('eac_after', 0):,.0f}"],
                ["Delta", f"${calc.get('delta', 0):,.0f}"],
            ]
            tbl = Table(kpi_data, colWidths=[6*cm, 6*cm])
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E75B6")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(tbl)

        doc.build(story)
        pdf_bytes = buf.getvalue()
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=scenario_{scenario_id}.pdf"},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/forecast")
async def export_forecast_csv():
    """Export forecast as CSV."""
    try:
        store = get_store()
        all_months = get_all_months(store)
        cm = "2026-04"

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["RU ID", "Name", "Month", "Baseline", "Actuals", "Forecast", "EAC"])

        for ru_id in store.ru_ids:
            if ru_id not in store.ru_details:
                continue
            ru = store.ru_details[ru_id]
            summary_by_month = {ms.month: ms for ms in ru.monthly_summary}
            baseline_data = store.baseline.get(ru_id, {})

            for month in all_months:
                ms = summary_by_month.get(month)
                baseline = baseline_data.get(month, 0)
                actuals = ms.actuals if ms and month < cm else 0
                forecast = ms.eac if ms and month >= cm else 0
                eac = actuals + forecast
                writer.writerow([
                    ru_id, ru.name, month,
                    round(baseline, 2), round(actuals, 2),
                    round(forecast, 2), round(eac, 2),
                ])

        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=forecast_export.csv"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
