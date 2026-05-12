"""
services/pptx_generator.py — python-pptx PowerPoint generation.
"""
from __future__ import annotations

import io
from datetime import datetime

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from config import PROJECT_NAME, CONTRACT_LABEL, CURRENT_MONTH
from services.analytics import (
    compute_health_score, compute_eac, compute_total_budget,
    compute_total_eac, format_currency, compute_headcount,
    compute_spent_to_date,
)

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
_BLUE = RGBColor(0x2E, 0x75, 0xB6)
_GREEN = RGBColor(0x70, 0xAD, 0x47)
_AMBER = RGBColor(0xFF, 0xC0, 0x00)
_RED = RGBColor(0xFF, 0x00, 0x00)
_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
_DARK = RGBColor(0x26, 0x26, 0x26)
_LIGHT_GREY = RGBColor(0xF2, 0xF2, 0xF2)


def _status_rgb(status: str) -> RGBColor:
    return {"green": _GREEN, "amber": _AMBER, "red": _RED}.get(status, _BLUE)


def _add_text_box(slide, left, top, width, height, text, font_size=14, bold=False,
                  color=_DARK, bg_color=None, align=PP_ALIGN.LEFT):
    txBox = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    if bg_color:
        txBox.fill.solid()
        txBox.fill.fore_color.rgb = bg_color
    return txBox


def _add_table(slide, data, left, top, width, height, header_bg=_BLUE):
    rows = len(data)
    cols = len(data[0]) if data else 1
    tbl = slide.shapes.add_table(rows, cols, Inches(left), Inches(top),
                                  Inches(width), Inches(height)).table

    col_width = Inches(width / cols)
    for c in range(cols):
        tbl.columns[c].width = col_width

    for r, row in enumerate(data):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(val)
            para = cell.text_frame.paragraphs[0]
            para.alignment = PP_ALIGN.CENTER
            run = para.runs[0] if para.runs else para.add_run()
            run.font.size = Pt(9 if r > 0 else 10)
            run.font.bold = (r == 0)
            if r == 0:
                run.font.color.rgb = _WHITE
                cell.fill.solid()
                cell.fill.fore_color.rgb = header_bg
            elif r % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = _LIGHT_GREY

    return tbl


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def generate_executive_pptx(store) -> bytes:
    prs = Presentation()
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6]  # blank

    # ------------------------------------------------------------------
    # Slide 1: Title
    # ------------------------------------------------------------------
    slide = prs.slides.add_slide(blank_layout)

    # Background rectangle (header bar)
    bg = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        Inches(0), Inches(0), Inches(13.33), Inches(2.5),
    )
    bg.fill.solid()
    bg.fill.fore_color.rgb = _BLUE
    bg.line.fill.background()

    _add_text_box(slide, 0.5, 0.4, 12, 1, PROJECT_NAME,
                  font_size=32, bold=True, color=_WHITE)
    _add_text_box(slide, 0.5, 1.4, 12, 0.7, f"Executive Briefing — {CURRENT_MONTH}",
                  font_size=18, color=_WHITE)
    _add_text_box(slide, 0.5, 2.8, 12, 0.5, CONTRACT_LABEL,
                  font_size=13, color=_DARK)
    _add_text_box(slide, 0.5, 3.5, 12, 0.5,
                  f"Generated: {datetime.now().strftime('%Y-%m-%d')}",
                  font_size=10, color=_DARK)

    # ------------------------------------------------------------------
    # Slide 2: Portfolio KPIs
    # ------------------------------------------------------------------
    slide2 = prs.slides.add_slide(blank_layout)

    hdr = slide2.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.33), Inches(0.9))
    hdr.fill.solid()
    hdr.fill.fore_color.rgb = _BLUE
    hdr.line.fill.background()
    _add_text_box(slide2, 0.3, 0.1, 12, 0.7, "Portfolio KPIs",
                  font_size=20, bold=True, color=_WHITE)

    total_budget = compute_total_budget(store)
    total_eac = compute_total_eac(store)
    variance = total_budget - total_eac
    variance_pct = (variance / total_budget * 100) if total_budget else 0
    headcount = compute_headcount(store)
    spent = sum(compute_spent_to_date(ru_id, store) for ru_id in store.ru_ids)

    kpis = [
        ("Total Budget", format_currency(total_budget), _BLUE),
        ("Spent to Date", format_currency(spent), _BLUE),
        ("Total EAC", format_currency(total_eac), _BLUE),
        ("Variance", f"{format_currency(variance)} ({variance_pct:+.1f}%)",
         _GREEN if variance >= 0 else _RED),
        ("Active Headcount", str(headcount), _BLUE),
        ("Number of RUs", str(len(store.ru_ids)), _BLUE),
    ]

    box_w = 2.0
    box_h = 1.4
    gap = 0.1
    start_x = 0.3
    y = 1.1
    for i, (label, value, color) in enumerate(kpis):
        x = start_x + i * (box_w + gap)
        if i == 3:  # wrap to second row
            x = start_x + (i - 3) * (box_w + gap)
            y = 1.1 + box_h + 0.3

        rect = slide2.shapes.add_shape(1, Inches(x), Inches(y), Inches(box_w), Inches(box_h))
        rect.fill.solid()
        rect.fill.fore_color.rgb = color
        rect.line.fill.background()

        # Value
        _add_text_box(slide2, x + 0.05, y + 0.1, box_w - 0.1, 0.7, value,
                      font_size=18, bold=True, color=_WHITE, align=PP_ALIGN.CENTER)
        # Label
        _add_text_box(slide2, x + 0.05, y + 0.85, box_w - 0.1, 0.45, label,
                      font_size=10, color=_WHITE, align=PP_ALIGN.CENTER)

    # ------------------------------------------------------------------
    # Slide 3: RU Health Matrix
    # ------------------------------------------------------------------
    slide3 = prs.slides.add_slide(blank_layout)

    hdr3 = slide3.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.33), Inches(0.9))
    hdr3.fill.solid()
    hdr3.fill.fore_color.rgb = _BLUE
    hdr3.line.fill.background()
    _add_text_box(slide3, 0.3, 0.1, 12, 0.7, "RU Health Matrix",
                  font_size=20, bold=True, color=_WHITE)

    health_rows = [["RU ID", "Name", "Phase", "Budget", "EAC", "Variance", "Health", "Score"]]
    for ru_id in store.ru_ids:
        if ru_id not in store.ru_details:
            continue
        ru = store.ru_details[ru_id]
        h = compute_health_score(ru_id, store)
        eac = compute_eac(ru_id, store)
        var = ru.total_budget - eac
        var_pct = (var / ru.total_budget * 100) if ru.total_budget else 0
        health_rows.append([
            ru_id,
            ru.name[:20],
            ru.phase,
            format_currency(ru.total_budget),
            format_currency(eac),
            f"{var_pct:+.1f}%",
            h["status"].upper(),
            f"{h['score']:.0f}",
        ])

    n_rows = len(health_rows)
    tbl_h = min(5.5, n_rows * 0.5 + 0.3)
    _add_table(slide3, health_rows, 0.3, 1.1, 12.7, tbl_h)

    # ------------------------------------------------------------------
    # Slide 4: Top Risks
    # ------------------------------------------------------------------
    slide4 = prs.slides.add_slide(blank_layout)

    hdr4 = slide4.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.33), Inches(0.9))
    hdr4.fill.solid()
    hdr4.fill.fore_color.rgb = _RED
    hdr4.line.fill.background()
    _add_text_box(slide4, 0.3, 0.1, 12, 0.7, "Top Risks & Issues",
                  font_size=20, bold=True, color=_WHITE)

    from services.insights_engine import generate_portfolio_insights
    insights = generate_portfolio_insights(store)
    critical = [i for i in insights if i.get("severity") in ("critical", "warning")][:8]

    risk_data = [["#", "Severity", "Title", "Description"]]
    for idx, insight in enumerate(critical, start=1):
        risk_data.append([
            str(idx),
            insight.get("severity", "").upper(),
            insight.get("title", "")[:30],
            insight.get("description", "")[:60],
        ])

    if len(risk_data) > 1:
        _add_table(slide4, risk_data, 0.3, 1.1, 12.7, 5.5)
    else:
        _add_text_box(slide4, 0.3, 2.0, 12, 1, "No critical risks identified.",
                      font_size=14, color=_GREEN)

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()
