"""
services/pdf_generator.py — ReportLab-based PDF generation.
"""
from __future__ import annotations

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable,
)

from config import PROJECT_NAME, CONTRACT_LABEL, CURRENT_MONTH
from services.analytics import (
    compute_health_score, compute_eac, compute_spent_to_date,
    compute_total_budget, compute_total_eac, format_currency, compute_headcount,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_HEADER_COLOR = colors.HexColor("#2E75B6")
_GREEN = colors.HexColor("#70AD47")
_AMBER = colors.HexColor("#FFC000")
_RED = colors.HexColor("#FF0000")
_LIGHT_GREY = colors.HexColor("#F2F2F2")
_WHITE = colors.white


def _status_color(status: str):
    return {"green": _GREEN, "amber": _AMBER, "red": _RED}.get(status, _LIGHT_GREY)


def _kv_table(data: list, col_widths=None) -> Table:
    """Create a simple key-value table."""
    style = TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), _LIGHT_GREY),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])
    return Table(data, colWidths=col_widths or [5 * cm, 10 * cm], style=style)


# ---------------------------------------------------------------------------
# Steering Report
# ---------------------------------------------------------------------------

def generate_steering_report(store) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=f"{PROJECT_NAME} – Steering Report",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title2", parent=styles["Title"],
        textColor=_HEADER_COLOR, fontSize=18, spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "H2", parent=styles["Heading2"],
        textColor=_HEADER_COLOR, fontSize=13, spaceBefore=12, spaceAfter=4,
    )
    normal = styles["Normal"]
    small = ParagraphStyle("Small", parent=normal, fontSize=8)

    story = []

    # Title block
    story.append(Paragraph(PROJECT_NAME, title_style))
    story.append(Paragraph(f"Steering Committee Report — {CURRENT_MONTH}", styles["Heading3"]))
    story.append(Paragraph(CONTRACT_LABEL, small))
    story.append(HRFlowable(width="100%", thickness=1, color=_HEADER_COLOR))
    story.append(Spacer(1, 0.4 * cm))

    # Portfolio KPIs
    total_budget = compute_total_budget(store)
    total_eac = compute_total_eac(store)
    variance = total_budget - total_eac
    variance_pct = (variance / total_budget * 100) if total_budget else 0
    headcount = compute_headcount(store)
    spent = sum(compute_spent_to_date(ru_id, store) for ru_id in store.ru_ids)

    story.append(Paragraph("Portfolio KPIs", h2_style))
    kpi_data = [
        ["Metric", "Value"],
        ["Total Budget", format_currency(total_budget)],
        ["Spent to Date", format_currency(spent)],
        ["Total EAC", format_currency(total_eac)],
        ["Variance", f"{format_currency(variance)} ({variance_pct:+.1f}%)"],
        ["Active Headcount", str(headcount)],
        ["Report Date", CURRENT_MONTH],
    ]
    kpi_table = Table(
        kpi_data,
        colWidths=[6 * cm, 8 * cm],
        style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), _HEADER_COLOR),
            ("TEXTCOLOR", (0, 0), (-1, 0), _WHITE),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 1), (-1, -1), _LIGHT_GREY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [_WHITE, _LIGHT_GREY]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ]),
    )
    story.append(kpi_table)
    story.append(Spacer(1, 0.5 * cm))

    # RU Health Matrix
    story.append(Paragraph("RU Health Summary", h2_style))
    health_data = [["RU ID", "Name", "Phase", "Budget", "EAC", "Variance", "Health"]]
    for ru_id in store.ru_ids:
        if ru_id not in store.ru_details:
            continue
        ru = store.ru_details[ru_id]
        h = compute_health_score(ru_id, store)
        eac = compute_eac(ru_id, store)
        var = ru.total_budget - eac
        var_pct = (var / ru.total_budget * 100) if ru.total_budget else 0
        health_data.append([
            ru_id,
            ru.name[:25],
            ru.phase,
            format_currency(ru.total_budget),
            format_currency(eac),
            f"{format_currency(var)} ({var_pct:+.0f}%)",
            f"{h['score']:.0f} ({h['status'].upper()})",
        ])

    health_table = Table(
        health_data,
        colWidths=[1.5 * cm, 4.5 * cm, 2 * cm, 2.5 * cm, 2.5 * cm, 3 * cm, 2.5 * cm],
        style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), _HEADER_COLOR),
            ("TEXTCOLOR", (0, 0), (-1, 0), _WHITE),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [_WHITE, _LIGHT_GREY]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ]),
    )
    # Color health column cells
    for i, ru_id in enumerate(store.ru_ids, start=1):
        if i < len(health_data):
            h = compute_health_score(ru_id, store)
            health_table.setStyle(TableStyle([
                ("BACKGROUND", (6, i), (6, i), _status_color(h["status"])),
                ("TEXTCOLOR", (6, i), (6, i), _WHITE),
            ]))

    story.append(health_table)
    story.append(Spacer(1, 0.5 * cm))

    # Approved changes
    if store.changes:
        story.append(Paragraph("Approved Changes (latest 10)", h2_style))
        chg_data = [["ID", "RU", "Description", "Impact", "Date"]]
        for chg in store.changes[-10:]:
            chg_data.append([
                chg.get("id", ""),
                chg.get("ru_id", ""),
                chg.get("description", "")[:40],
                format_currency(chg.get("cost_impact", 0)),
                chg.get("approved_date", ""),
            ])
        chg_table = Table(
            chg_data,
            colWidths=[2 * cm, 2 * cm, 7 * cm, 2.5 * cm, 2 * cm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), _HEADER_COLOR),
                ("TEXTCOLOR", (0, 0), (-1, 0), _WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [_WHITE, _LIGHT_GREY]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ]),
        )
        story.append(chg_table)

    # Footer
    story.append(Spacer(1, 1 * cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    story.append(Paragraph(
        f"Generated by {PROJECT_NAME} on {datetime.now().strftime('%Y-%m-%d %H:%M')} UTC",
        small,
    ))

    doc.build(story)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Executive Summary (simplified)
# ---------------------------------------------------------------------------

def generate_executive_summary(store) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=2.5 * cm,
        leftMargin=2.5 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=f"{PROJECT_NAME} – Executive Summary",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ExecTitle", parent=styles["Title"],
        textColor=_HEADER_COLOR, fontSize=20,
    )
    normal = styles["Normal"]
    small = ParagraphStyle("Small2", parent=normal, fontSize=8)

    story = []
    story.append(Paragraph(f"{PROJECT_NAME}", title_style))
    story.append(Paragraph(f"Executive Summary — {CURRENT_MONTH}", styles["Heading2"]))
    story.append(Paragraph(CONTRACT_LABEL, small))
    story.append(HRFlowable(width="100%", thickness=1, color=_HEADER_COLOR))
    story.append(Spacer(1, 0.5 * cm))

    total_budget = compute_total_budget(store)
    total_eac = compute_total_eac(store)
    variance = total_budget - total_eac
    headcount = compute_headcount(store)

    summary_data = [
        ["Portfolio Budget", format_currency(total_budget)],
        ["EAC", format_currency(total_eac)],
        ["Variance", format_currency(variance)],
        ["Headcount", str(headcount)],
        ["RUs", str(len(store.ru_ids))],
    ]

    tbl = Table(
        summary_data,
        colWidths=[6 * cm, 6 * cm],
        style=TableStyle([
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [_WHITE, _LIGHT_GREY]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ]),
    )
    story.append(tbl)
    story.append(Spacer(1, 0.5 * cm))

    from services.insights_engine import generate_narrative
    narrative = generate_narrative(store)
    for para in narrative.split("\n\n"):
        if para.strip():
            story.append(Paragraph(para.strip(), normal))
            story.append(Spacer(1, 0.3 * cm))

    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    story.append(Paragraph(
        f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} UTC",
        small,
    ))

    doc.build(story)
    return buf.getvalue()
