"""PDF report builder for startupsVAL. All calculations are supplied by the Python valuation engines."""
from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    KeepTogether,
)

NAVY = colors.HexColor("#101C2E")
CYAN = colors.HexColor("#00AFC2")
GOLD = colors.HexColor("#D9A928")
PALE = colors.HexColor("#EAF1F7")
GREY = colors.HexColor("#5C6877")


def _fmt(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:,.2f}"
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, (dict, list, tuple)):
        return str(value)
    return str(value)


def _table(rows, widths=None, header=True):
    table = Table(rows, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D6DEE7")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands += [("BACKGROUND", (0, 0), (-1, 0), NAVY),
                     ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                     ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
        if len(rows) > 1:
            commands.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]))
    table.setStyle(TableStyle(commands))
    return table


def build_valuation_pdf(payload: dict[str, Any]) -> bytes:
    """Build a downloadable PDF from already-calculated app outputs; performs no valuation calculations."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=17*mm, leftMargin=17*mm,
        topMargin=17*mm, bottomMargin=17*mm,
        title=f"startupsVAL Valuation Report - {payload.get('company', 'Startup')}",
        author="startupsVAL | Study Group 11, IIM Shillong",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="BrandTitle", parent=styles["Title"], textColor=NAVY,
                              fontName="Helvetica-Bold", fontSize=22, leading=27, alignment=TA_LEFT, spaceAfter=4))
    styles.add(ParagraphStyle(name="CoverBrand", parent=styles["Title"], textColor=colors.white,
                              fontName="Helvetica-Bold", fontSize=30, leading=36, alignment=TA_LEFT, spaceAfter=8))
    styles.add(ParagraphStyle(name="CoverSub", parent=styles["Normal"], textColor=colors.HexColor("#B9D7E5"),
                              fontSize=10, leading=15, alignment=TA_LEFT))
    styles.add(ParagraphStyle(name="CoverCompany", parent=styles["Heading1"], textColor=colors.white,
                              fontName="Helvetica-Bold", fontSize=25, leading=31, alignment=TA_LEFT))
    styles.add(ParagraphStyle(name="Subtle", parent=styles["Normal"], textColor=GREY, fontSize=8.5, leading=12))
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading2"], textColor=NAVY,
                              fontSize=13, leading=17, spaceBefore=12, spaceAfter=6))
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8, leading=11))
    styles.add(ParagraphStyle(name="Callout", parent=styles["BodyText"], backColor=PALE,
                              borderColor=CYAN, borderWidth=0.6, borderPadding=7, fontSize=8.5, leading=12))
    story = []
    company = payload.get("company") or "Startup"
    assessment = payload.get("assessment") or {}
    report = payload.get("financial_report") or {}
    results = report.get("Valuation Results", {}) or {}

    story += [Spacer(1, 38*mm),
              Paragraph("startupsVAL", styles["CoverBrand"]),
              Paragraph("STARTUP VALUATION<br/>&amp; INTELLIGENCE REPORT", styles["CoverSub"]),
              Spacer(1, 28*mm), Paragraph(company, styles["CoverCompany"]),
              Paragraph(f"Stage: {_fmt(report.get('Stage', payload.get('stage', '—')))}<br/>Industry: {_fmt(assessment.get('industry', '—'))}<br/>Generated: {datetime.now().strftime('%d %b %Y')}", styles["CoverSub"]),
              Spacer(1, 38*mm),
              Paragraph("ACADEMIC PROJECT · STUDY GROUP 11 · IIM SHILLONG", styles["CoverSub"]),
              PageBreak(),
              Paragraph("Report overview", styles["BrandTitle"]),
              Paragraph("Important: This report is an academic decision-support output. Valuations are indicative, depend on user-supplied assumptions and source quality, and are not investment advice.", styles["Callout"])]

    story.append(Paragraph("1. Executive summary", styles["Section"]))
    story.append(Paragraph(f"Business model: {_fmt(assessment.get('business_model', 'Not identified'))}", styles["BodyText"]))
    if assessment.get("reasoning"):
        story.append(Paragraph(f"AI / manual assessment: {_fmt(assessment['reasoning'])}", styles["Small"]))
    ai_narrative = payload.get("ai_narrative")
    if ai_narrative:
        story.append(Paragraph("Analyst commentary", styles["Heading3"]))
        story.append(Paragraph(_fmt(ai_narrative).replace("\\n", "<br/>"), styles["Small"]))
    story.append(Spacer(1, 2*mm))

    story.append(Paragraph("2. Valuation outputs", styles["Section"]))
    valuation_rows = [["Method", "Valuation basis", "Estimate (₹ Cr)"]]
    method_labels = [
        ("Revenue Multiples", "Revenue Multiple", "Equity value", "Equity Value"),
        ("VC Method", "VC Method", "Pre-money valuation", "Pre-Money Valuation"),
        ("DCF", "DCF / FCFF", "Equity value", "Equity Value"),
        ("Scorecard", "Scorecard", "Pre-money valuation", "Adjusted Pre-Money Valuation"),
    ]
    for key, label, basis, value_key in method_labels:
        item = results.get(key)
        if item and item.get(value_key) is not None:
            valuation_rows.append([label, basis, _fmt(item.get(value_key))])
    if len(valuation_rows) == 1:
        valuation_rows.append(["No valuation output", "—", "—"])
    story.append(_table(valuation_rows, [48*mm, 65*mm, 55*mm]))
    story.append(Paragraph("Do not combine outputs with different valuation bases into a single range. Revenue and DCF methods above report equity value; VC and Scorecard methods report pre-money valuation.", styles["Subtle"]))

    story.append(Paragraph("3. Key assumptions", styles["Section"]))
    assumptions = payload.get("assumptions") or {}
    assumption_rows = [["Input", "Value"]] + [[_fmt(k), _fmt(v)] for k, v in assumptions.items()]
    if len(assumption_rows) == 1:
        assumption_rows.append(["No assumptions supplied", "—"])
    story.append(_table(assumption_rows, [95*mm, 73*mm]))

    story.append(Paragraph("4. Method details", styles["Section"]))
    for key, label in [("Revenue Multiples", "Revenue Multiple"), ("VC Method", "Venture Capital Method"), ("DCF", "Discounted Cash Flow"), ("Scorecard", "Scorecard Method")]:
        item = results.get(key)
        if item:
            story.append(Paragraph(label, styles["Heading3"]))
            detail_rows = [["Metric", "Value"]] + [[_fmt(k), _fmt(v)] for k, v in item.items() if not isinstance(v, (dict, list))]
            story.append(_table(detail_rows, [95*mm, 73*mm]))
            story.append(Spacer(1, 2*mm))

    insights = payload.get("insights") or {}
    story.append(Paragraph("5. Valuation interpretation and diligence", styles["Section"]))
    for driver in insights.get("drivers", []):
        story.append(Paragraph(f"• {_fmt(driver)}", styles["Small"]))
    for flag in insights.get("flags", []):
        story.append(Paragraph(f"<b>{_fmt(flag.get('level', 'Review'))}: {_fmt(flag.get('title', 'Diligence item'))}</b> — {_fmt(flag.get('detail', ''))}", styles["Small"]))
    if not insights.get("drivers") and not insights.get("flags"):
        story.append(Paragraph("No additional rule-based drivers or flags were available.", styles["Small"]))
    missing = assessment.get("missing_information", [])
    if missing:
        story.append(Paragraph("Information gaps identified", styles["Heading3"]))
        for item in missing:
            story.append(Paragraph(f"• {_fmt(item)}", styles["Small"]))

    peer_rows = payload.get("peer_rows") or []
    if peer_rows:
        story.append(Paragraph("6. Comparable-company research records", styles["Section"]))
        peer_table = [["Company", "Business model", "EV (₹ Cr)", "Revenue (₹ Cr)", "Verified", "Source"]]
        for peer in peer_rows:
            peer_table.append([
                _fmt(peer.get("Company", peer.get("company", ""))),
                _fmt(peer.get("Business model", peer.get("business_model", ""))),
                _fmt(peer.get("Enterprise value (₹ Cr)", peer.get("enterprise_value", ""))),
                _fmt(peer.get("Revenue (₹ Cr)", peer.get("revenue", ""))),
                _fmt(peer.get("Verified", peer.get("verified", "No"))),
                _fmt(peer.get("Source URL", peer.get("source_url", ""))),
            ])
        story.append(_table(peer_table, [25*mm, 38*mm, 22*mm, 23*mm, 17*mm, 43*mm]))
        story.append(Paragraph("Peer records are reproduced as entered in the research workspace. Candidate suggestions are not confirmed comparables unless independently verified. The report does not imply that unverified records support the valuation.", styles["Subtle"]))

    scenario_rows = payload.get("scenario_rows") or []
    if scenario_rows:
        story.append(Paragraph("7. Operating and VC scenario analysis", styles["Section"]))
        cols = ["Scenario", "Scenario revenue (₹ Cr)", "EV (₹ Cr)", "Equity value (₹ Cr)", "VC pre-money (₹ Cr)"]
        data = [cols]
        for row in scenario_rows:
            data.append([_fmt(row.get("Scenario")), _fmt(row.get("Scenario revenue (₹ Cr)")),
                         _fmt(row.get("Enterprise value (₹ Cr)")), _fmt(row.get("Equity value (₹ Cr)")),
                         _fmt(row.get("VC pre-money (₹ Cr)"))])
        story.append(_table(data, [25*mm, 36*mm, 29*mm, 38*mm, 37*mm]))

    dcf_scenario = payload.get("dcf_scenario")
    if dcf_scenario:
        story.append(Paragraph("8. DCF sensitivity analysis", styles["Section"]))
        story.append(Paragraph(f"Base-case enterprise value: ₹{_fmt(dcf_scenario.get('base_case', {}).get('Enterprise Value'))} Cr; equity value: ₹{_fmt(dcf_scenario.get('base_case', {}).get('Equity Value'))} Cr.", styles["Small"]))
        sensitivity = dcf_scenario.get("sensitivity", {}) or {}
        wacc_values = dcf_scenario.get("wacc_values", [])
        growth_values = dcf_scenario.get("growth_values", [])
        grid = [["WACC / g"] + [f"{_fmt(g)}%" for g in growth_values]]
        for wacc in wacc_values:
            row = [f"{_fmt(wacc)}%"]
            for growth in growth_values:
                value = sensitivity.get(wacc, sensitivity.get(str(wacc), {}))
                if isinstance(value, dict):
                    cell = value.get(growth, value.get(str(growth), "—"))
                else:
                    cell = "—"
                if isinstance(cell, dict):
                    cell = cell.get("Equity Value", cell.get("equity_value", "—"))
                row.append(_fmt(cell))
            grid.append(row)
        if len(grid) > 1:
            story.append(_table(grid))
        story.append(Paragraph("Sensitivity results are scenario outputs, not a confidence interval. WACC must exceed perpetual growth for each valid DCF calculation.", styles["Subtle"]))

    warnings = report.get("Warnings", []) or []
    if warnings:
        story.append(Paragraph("Important engine warnings", styles["Section"]))
        for warning in warnings:
            story.append(Paragraph(f"• {_fmt(warning)}", styles["Small"]))

    story.append(Spacer(1, 8*mm))
    story.append(Paragraph("Academic project by Study Group 11, IIM Shillong", styles["Subtle"]))
    story.append(Paragraph("Gawali Mayur Milind · Jayanth P Talkad · Dhvaritha Ravisankar · K.Guru Krishna Sathwik · Shivangi Prakash", styles["Subtle"]))
    story.append(Paragraph("IIM Shillong, Umsawli, Shillong, Meghalaya, India", styles["Subtle"]))

    def cover_page(canvas, document):
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.rect(0, 0, A4[0], A4[1], stroke=0, fill=1)
        canvas.setFillColor(CYAN)
        canvas.rect(0, 0, 8*mm, A4[1], stroke=0, fill=1)
        canvas.setFillColor(GOLD)
        canvas.rect(8*mm, 0, 2*mm, A4[1], stroke=0, fill=1)
        canvas.restoreState()

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#D6DEE7"))
        canvas.line(17*mm, 13*mm, A4[0]-17*mm, 13*mm)
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(GREY)
        canvas.drawString(17*mm, 8*mm, "startupsVAL · Academic prototype · Indicative valuation only")
        canvas.drawRightString(A4[0]-17*mm, 8*mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=cover_page, onLaterPages=footer)
    return buffer.getvalue()
