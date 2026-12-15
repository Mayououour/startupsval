"""Branded startupsVAL PDF report. Financial figures are never recalculated here."""
from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
from html import escape
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, Image, Flowable, NextPageTemplate
)
from reportlab.lib.utils import ImageReader

NAVY = colors.HexColor("#0B1B32")
BLUE = colors.HexColor("#0759D8")
CYAN = colors.HexColor("#00AFC2")
ORANGE = colors.HexColor("#F15A24")
PALE = colors.HexColor("#EEF4FA")
GREY = colors.HexColor("#5D6B7B")
DARK = colors.HexColor("#17283D")
WHITE = colors.white
PAGE_W, PAGE_H = A4
ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "report_assets"


def _fmt(value: Any) -> str:
    if value is None or value == "":
        return "—"
    if isinstance(value, float):
        return f"{value:,.2f}"
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, (dict, list, tuple)):
        return str(value).replace("₹", "Rs")
    return str(value).replace("₹", "Rs")


def _p(value: Any) -> str:
    # Use ASCII Rs because ReportLab's built-in Helvetica font lacks the rupee glyph.
    return escape(_fmt(value)).replace("₹", "Rs").replace("\\n", "<br/>")


def _markdown_blocks(text: str, styles):
    """Render headings, bullets and paragraphs from the AI insight Markdown."""
    blocks = []
    paragraph_lines = []

    def flush_paragraph():
        if paragraph_lines:
            blocks.append(Paragraph("<br/>".join(escape(line) for line in paragraph_lines), styles["BodySV"]))
            paragraph_lines.clear()

    for raw in str(text or "").splitlines():
        line = raw.strip()
        if not line:
            flush_paragraph()
        elif line.startswith("### "):
            flush_paragraph()
            blocks.append(Paragraph(escape(line[4:]), styles["SubTitleSV"]))
        elif line.startswith("## "):
            flush_paragraph()
            blocks.append(Paragraph(escape(line[3:]), styles["SectionTitle"]))
        elif line.startswith("# "):
            flush_paragraph()
            blocks.append(Paragraph(escape(line[2:]), styles["ReportTitle"]))
        elif line.startswith(("- ", "* ", "• ")):
            flush_paragraph()
            blocks.append(Paragraph("• " + escape(line[2:]), styles["BodySV"]))
        else:
            paragraph_lines.append(line)
    flush_paragraph()
    return blocks


def _table(rows, widths=None, header=True, font_size=8.0):
    safe_rows = []
    for ridx, row in enumerate(rows):
        safe_rows.append([
            Paragraph(_p(cell), ParagraphStyle(
                f"cell_{ridx}_{cidx}", fontName="Helvetica-Bold" if header and ridx == 0 else "Helvetica",
                fontSize=font_size, leading=font_size + 3,
                textColor=WHITE if header and ridx == 0 else DARK
            )) for cidx, cell in enumerate(row)
        ])
    tbl = Table(safe_rows, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    cmds = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D5DFE9")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]
    if header:
        cmds += [("BACKGROUND", (0, 0), (-1, 0), NAVY)]
        if len(rows) > 1:
            cmds.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PALE]))
    tbl.setStyle(TableStyle(cmds))
    return tbl


class FinanceIconStrip(Flowable):
    """Small vector finance icons/cards; no external icon dependency."""
    def __init__(self, items, width=176*mm, height=25*mm):
        super().__init__()
        self.items, self.width, self.height = items, width, height

    def draw(self):
        c = self.canv
        n = max(1, len(self.items))
        gap = 3*mm
        card_w = (self.width - gap*(n-1))/n
        for i, (label, value, symbol) in enumerate(self.items):
            x = i*(card_w+gap)
            c.setFillColor(colors.HexColor("#F2F6FB"))
            c.roundRect(x, 0, card_w, self.height, 2.5*mm, fill=1, stroke=0)
            c.setFillColor(BLUE if i % 2 == 0 else CYAN)
            c.circle(x+7*mm, self.height-7*mm, 3.2*mm, fill=1, stroke=0)
            c.setFillColor(WHITE)
            c.setFont("Helvetica-Bold", 7)
            c.drawCentredString(x+7*mm, self.height-9.2*mm, symbol[:2])
            c.setFillColor(GREY)
            c.setFont("Helvetica", 6.4)
            c.drawString(x+13*mm, self.height-6.2*mm, str(label)[:22])
            c.setFillColor(NAVY)
            c.setFont("Helvetica-Bold", 8)
            c.drawString(x+5*mm, 5*mm, str(value)[:24])


def _styles():
    s = getSampleStyleSheet()
    s.add(ParagraphStyle(name="ReportTitle", parent=s["Title"], fontName="Helvetica-Bold",
                         fontSize=23, leading=29, textColor=NAVY, spaceAfter=8))
    s.add(ParagraphStyle(name="SectionTitle", parent=s["Heading2"], fontName="Helvetica-Bold",
                         fontSize=14.5, leading=19, textColor=NAVY, spaceBefore=13, spaceAfter=8,
                         keepWithNext=True))
    s.add(ParagraphStyle(name="SubTitleSV", parent=s["Heading3"], fontName="Helvetica-Bold",
                         fontSize=10.5, leading=14, textColor=BLUE, spaceBefore=9, spaceAfter=5,
                         keepWithNext=True))
    s.add(ParagraphStyle(name="BodySV", parent=s["BodyText"], fontSize=9.1, leading=13.5,
                         textColor=DARK, spaceAfter=4))
    s.add(ParagraphStyle(name="SmallSV", parent=s["BodyText"], fontSize=7.8, leading=11,
                         textColor=GREY, spaceAfter=3))
    s.add(ParagraphStyle(name="CalloutSV", parent=s["BodyText"], fontSize=8.8, leading=13,
                         textColor=NAVY, backColor=PALE, borderColor=CYAN,
                         borderWidth=.6, borderPadding=7, spaceBefore=3, spaceAfter=6))
    s.add(ParagraphStyle(name="CoverBrandSV", parent=s["Title"], fontName="Helvetica-Bold",
                         fontSize=28, leading=32, textColor=WHITE, alignment=TA_LEFT))
    s.add(ParagraphStyle(name="CoverCompanySV", parent=s["Title"], fontName="Helvetica-Bold",
                         fontSize=25, leading=30, textColor=WHITE, alignment=TA_LEFT))
    s.add(ParagraphStyle(name="CoverMetaSV", parent=s["Normal"], fontSize=10, leading=15,
                         textColor=colors.HexColor("#D9E8F5")))
    s.add(ParagraphStyle(name="CreditSV", parent=s["BodyText"], fontSize=10, leading=16,
                         textColor=DARK, alignment=TA_CENTER))
    return s


class SVDocTemplate(BaseDocTemplate):
    def __init__(self, buffer, **kwargs):
        super().__init__(buffer, **kwargs)
        cover_frame = Frame(20*mm, 18*mm, PAGE_W-40*mm, PAGE_H-36*mm,
                            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="cover")
        # Reserve clear space beneath the template header/logo on every interior page.
        content_frame = Frame(19*mm, 22*mm, PAGE_W-38*mm, PAGE_H-62*mm,
                              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="content")
        self.addPageTemplates([
            PageTemplate(id="Cover", frames=[cover_frame], onPage=self.draw_cover),
            PageTemplate(id="Interior", frames=[content_frame], onPage=self.draw_interior),
        ])

    def draw_cover(self, canvas, doc):
        canvas.saveState()
        bg = ASSETS / "report_cover.webp"
        if bg.exists():
            canvas.drawImage(str(bg), 0, 0, width=PAGE_W, height=PAGE_H, preserveAspectRatio=False, mask="auto")
        else:
            canvas.setFillColor(NAVY); canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
        logo = ROOT / "startupsVAL_logo.png"
        if logo.exists():
            canvas.drawImage(str(logo), 19*mm, PAGE_H-37*mm, width=32*mm, height=18*mm,
                             preserveAspectRatio=True, mask="auto", anchor="sw")
        canvas.restoreState()

    def draw_interior(self, canvas, doc):
        canvas.saveState()
        bg = ASSETS / "report_interior.webp"
        if bg.exists():
            canvas.drawImage(str(bg), 0, 0, width=PAGE_W, height=PAGE_H, preserveAspectRatio=False, mask="auto")
        else:
            canvas.setFillColor(WHITE); canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
        canvas.setFillColor(WHITE)
        canvas.rect(PAGE_W-31*mm, 4*mm, 22*mm, 10*mm, fill=1, stroke=0)
        canvas.setFillColor(GREY)
        canvas.setFont("Helvetica", 7)
        canvas.drawRightString(PAGE_W-18*mm, 8*mm, f"Page {doc.page}")
        canvas.restoreState()


def build_valuation_pdf(payload: dict[str, Any]) -> bytes:
    """Create a branded report from existing outputs. No AI/API calls and no valuation calculations."""
    buffer = BytesIO()
    company = payload.get("company") or "Startup"
    assessment = payload.get("assessment") or {}
    report = payload.get("financial_report") or {}
    results = report.get("Valuation Results", {}) or {}
    assumptions = payload.get("assumptions") or {}
    insights = payload.get("insights") or {}
    styles = _styles()

    doc = SVDocTemplate(
        buffer, pagesize=A4, title=f"startupsVAL Startup Valuation Report - {company}",
        author="startupsVAL | Study Group 11, IIM Shillong"
    )
    story = []

    # Cover uses the user's supplied dark background and logo.
    story += [
        Spacer(1, 62*mm),
        Paragraph("STARTUP VALUATION<br/>&amp; INTELLIGENCE REPORT", styles["CoverBrandSV"]),
        Spacer(1, 8*mm),
        Paragraph(_p(company), styles["CoverCompanySV"]),
        Spacer(1, 4*mm),
        Paragraph(
            f"Industry: {_p(assessment.get('industry', 'Not specified'))}<br/>"
            f"Stage: {_p(report.get('Stage', payload.get('stage', 'Not specified')))}<br/>"
            f"Prepared: {datetime.now().strftime('%d %B %Y')}",
            styles["CoverMetaSV"]
        ),
        Spacer(1, 78*mm),
        Paragraph("CONFIDENTIAL · ACADEMIC DECISION-SUPPORT REPORT", styles["CoverMetaSV"]),
        PageBreak(),
    ]

    # 1 Executive summary
    story.append(Paragraph("Report overview", styles["ReportTitle"]))
    story.append(Paragraph(
        "This report presents an indicative startup valuation based on information and assumptions supplied "
        "to startupsVAL. Financial outputs are calculated by the Python valuation engine. AI-generated "
        "commentary, when available, is interpretive and does not alter those outputs.",
        styles["CalloutSV"
    ]))
    story.append(Paragraph("1. Executive summary", styles["SectionTitle"]))
    story.append(Paragraph(f"<b>Business model:</b> {_p(assessment.get('business_model', 'Not identified'))}", styles["BodySV"]))
    story.append(Paragraph(f"<b>Industry:</b> {_p(assessment.get('industry', 'Not specified'))} &nbsp;&nbsp; "
                           f"<b>Stage:</b> {_p(report.get('Stage', payload.get('stage', '—')))}", styles["BodySV"]))
    if assessment.get("reasoning"):
        story.append(Paragraph(f"<b>Assessment:</b> {_p(assessment['reasoning'])}", styles["BodySV"]))

    revenue = assumptions.get("Annual revenue (Rs Cr)", assumptions.get("Annual revenue (₹ Cr)", assumptions.get("revenue", "—")))
    evrev = assumptions.get("EV/Revenue multiple (x)", assumptions.get("revenue_multiple", "—"))
    debt = assumptions.get("Debt (Rs Cr)", assumptions.get("Debt (₹ Cr)", assumptions.get("debt", "—")))
    cash = assumptions.get("Cash (Rs Cr)", assumptions.get("Cash (₹ Cr)", assumptions.get("cash", "—")))
    story.append(FinanceIconStrip([
        ("Annual revenue (Rs Cr)", _fmt(revenue), "Rs"),
        ("EV / Revenue", _fmt(evrev), "x"),
        ("Debt", _fmt(debt), "D"),
        ("Cash", _fmt(cash), "C"),
    ]))

    # 2 Company profile
    story.append(Paragraph("2. Company profile", styles["SectionTitle"]))
    profile_rows = [
        ["Profile item", "Details"],
        ["Company", company],
        ["Industry", assessment.get("industry", "Not specified")],
        ["Business model", assessment.get("business_model", "Not specified")],
        ["Startup stage", report.get("Stage", payload.get("stage", "Not specified"))],
        ["Assessment confidence", assessment.get("confidence", "Not available")],
    ]
    story.append(_table(profile_rows, [48*mm, 124*mm]))
    story.append(Paragraph("Financial profile at a glance", styles["SubTitleSV"]))
    story.append(Paragraph(
        "The icon cards above use finance-themed vector illustrations to highlight core financial inputs. "
        "They are visual cues only; all figures are taken from the submitted assumptions.",
        styles["SmallSV"]
    ))

    # 3 Methodology
    story.append(Paragraph("3. Valuation methodology and outputs", styles["SectionTitle"]))
    story.append(Paragraph(
        "Only methods that produced an output are shown. Equity value and pre-money valuation are distinct "
        "bases and should not be combined into one valuation range.",
        styles["CalloutSV"]
    ))
    method_labels = [
        ("Revenue Multiples", "Revenue Multiple", "Equity value", "Equity Value"),
        ("VC Method", "Venture Capital Method", "Pre-money valuation", "Pre-Money Valuation"),
        ("DCF", "Discounted Cash Flow (FCFF)", "Equity value", "Equity Value"),
        ("Scorecard", "Scorecard Method", "Pre-money valuation", "Adjusted Pre-Money Valuation"),
    ]
    valuation_rows = [["Method", "Valuation basis", "Estimate (₹ Cr)"]]
    for key, label, basis, value_key in method_labels:
        item = results.get(key)
        if item and item.get(value_key) is not None:
            valuation_rows.append([label, basis, _fmt(item.get(value_key))])
    if len(valuation_rows) == 1:
        valuation_rows.append(["No valuation output", "—", "—"])
    story.append(_table(valuation_rows, [48*mm, 73*mm, 51*mm]))
    story.append(Paragraph("Method-wise calculation details", styles["SubTitleSV"]))
    for key, label, _, _ in method_labels:
        item = results.get(key)
        if item:
            story.append(Paragraph(label, styles["SubTitleSV"]))
            rows = [["Metric", "Calculated / supplied value"]]
            rows.extend([[_fmt(k), _fmt(v)] for k, v in item.items() if not isinstance(v, (dict, list))])
            story.append(_table(rows, [75*mm, 97*mm], font_size=7.1))

    # 4 Assumptions
    story.append(Paragraph("4. Key assumptions and financial inputs", styles["SectionTitle"]))
    assumption_rows = [["Input", "Value"]] + [[_fmt(k), _fmt(v)] for k, v in assumptions.items()]
    if len(assumption_rows) == 1:
        assumption_rows.append(["No assumptions supplied", "—"])
    story.append(_table(assumption_rows, [95*mm, 77*mm]))

    # 5 AI + deterministic insights
    story.append(Paragraph("5. AI insights and analyst interpretation", styles["SectionTitle"]))
    narrative = payload.get("ai_narrative")
    if narrative:
        story.append(Paragraph("AI analyst commentary", styles["SubTitleSV"]))
        story.extend(_markdown_blocks(narrative, styles))
    else:
        story.append(Paragraph(
            "AI narrative commentary was not available for this report. The rule-based analysis below "
            "was generated from the Python valuation outputs and remains available.",
            styles["CalloutSV"]
        ))
    story.append(Paragraph("Method comparison", styles["SubTitleSV"]))
    comparison = insights.get("comparison", {}) or {}
    if comparison:
        for k, v in comparison.items():
            story.append(Paragraph(f"<b>{_p(k)}:</b> {_p(v)}", styles["BodySV"]))
    methods = insights.get("methods", []) or []
    if methods:
        rows = [["Method", "Value (₹ Cr)", "Valuation basis", "Interpretation"]]
        for m in methods:
            rows.append([m.get("method", ""), _fmt(m.get("value_inr_cr")), m.get("valuation_basis", ""), m.get("what_it_measures", "")])
        story.append(_table(rows, [32*mm, 25*mm, 38*mm, 77*mm], font_size=6.8))
    for explanation in insights.get("method_explanations", []) or []:
        story.append(Paragraph(f"<b>{_p(explanation.get('title'))}</b> — {_p(explanation.get('detail'))}", styles["BodySV"]))
    if insights.get("drivers"):
        story.append(Paragraph("Key valuation drivers", styles["SubTitleSV"]))
        for d in insights["drivers"]:
            story.append(Paragraph(f"• {_p(d)}", styles["BodySV"]))
    if insights.get("flags"):
        story.append(Paragraph("Risk and diligence flags", styles["SubTitleSV"]))
        flag_rows = [["Severity", "Issue", "Detail"]]
        for f in insights["flags"]:
            flag_rows.append([f.get("level", "Review"), f.get("title", "Review item"), f.get("detail", "")])
        story.append(_table(flag_rows, [25*mm, 43*mm, 104*mm], font_size=7))
    if assessment.get("missing_information"):
        story.append(Paragraph("Information gaps", styles["SubTitleSV"]))
        for m in assessment["missing_information"]:
            story.append(Paragraph(f"• {_p(m)}", styles["BodySV"]))
    for limitation in insights.get("limitations", []) or []:
        story.append(Paragraph(f"• {_p(limitation)}", styles["SmallSV"]))

    # 6 Peers
    peer_rows = payload.get("peer_rows") or []
    story.append(Paragraph("6. Comparable-company analysis", styles["SectionTitle"]))
    if peer_rows:
        peer_table = [["Company", "Business model", "EV (₹ Cr)", "Revenue (₹ Cr)", "Verified", "Source"]]
        for peer in peer_rows:
            peer_table.append([
                peer.get("Company", peer.get("company", "")),
                peer.get("Business model", peer.get("business_model", "")),
                _fmt(peer.get("Enterprise value (₹ Cr)", peer.get("enterprise_value", ""))),
                _fmt(peer.get("Revenue (₹ Cr)", peer.get("revenue", ""))),
                _fmt(peer.get("Verified", peer.get("verified", "No"))),
                peer.get("Source URL", peer.get("source_url", "")),
            ])
        story.append(_table(peer_table, [25*mm, 40*mm, 23*mm, 24*mm, 17*mm, 43*mm], font_size=6.2))
        story.append(Paragraph(
            "Peer records are reproduced as entered. Only independently verified, period-compatible records "
            "should be used in benchmark calculations. AI candidate suggestions are research leads, not verified peers.",
            styles["SmallSV"]
        ))
    else:
        story.append(Paragraph("No comparable-company records were supplied for this analysis.", styles["BodySV"]))

    # 7 Scenarios
    story.append(Paragraph("7. Scenario analysis", styles["SectionTitle"]))
    scenario_rows = payload.get("scenario_rows") or []
    if scenario_rows:
        data = [["Scenario", "Revenue (₹ Cr)", "EV (₹ Cr)", "Equity (₹ Cr)", "VC pre-money (₹ Cr)"]]
        for row in scenario_rows:
            data.append([_fmt(row.get("Scenario")), _fmt(row.get("Scenario revenue (₹ Cr)")),
                         _fmt(row.get("Enterprise value (₹ Cr)")), _fmt(row.get("Equity value (₹ Cr)")),
                         _fmt(row.get("VC pre-money (₹ Cr)"))])
        story.append(_table(data, [27*mm, 34*mm, 31*mm, 37*mm, 43*mm]))
    else:
        story.append(Paragraph("No operating scenarios were generated for this report.", styles["BodySV"]))

    # 8 Sensitivity
    story.append(Paragraph("8. Sensitivity analysis", styles["SectionTitle"]))
    dcf = payload.get("dcf_scenario")
    if dcf:
        base = dcf.get("base_case", {}) or {}
        story.append(Paragraph(
            f"Base case — Enterprise value: ₹{_fmt(base.get('Enterprise Value'))} Cr; "
            f"Equity value: ₹{_fmt(base.get('Equity Value'))} Cr.",
            styles["BodySV"]
        ))
        sensitivity = dcf.get("sensitivity", {}) or {}
        wacc_values, growth_values = dcf.get("wacc_values", []), dcf.get("growth_values", [])
        grid = [["WACC / g"] + [f"{_fmt(g)}%" for g in growth_values]]
        for wacc in wacc_values:
            vals = sensitivity.get(wacc, sensitivity.get(str(wacc), {}))
            row = [f"{_fmt(wacc)}%"]
            for growth in growth_values:
                cell = vals.get(growth, vals.get(str(growth), "—")) if isinstance(vals, dict) else "—"
                if isinstance(cell, dict):
                    cell = cell.get("Equity Value", cell.get("equity_value", "—"))
                row.append(_fmt(cell))
            grid.append(row)
        if len(grid) > 1:
            story.append(_table(grid))
    else:
        story.append(Paragraph("No DCF sensitivity grid was generated. This section is not applicable where a DCF forecast was not supplied.", styles["BodySV"]))

    # 9 Conclusion and limitations
    story.append(Paragraph("9. Conclusion and diligence priorities", styles["SectionTitle"]))
    story.append(Paragraph(
        "The outputs in this report are indicative and should be interpreted in the context of the selected "
        "method, financial basis, assumptions, source quality and startup stage. The report does not constitute "
        "an offer, fairness opinion or investment recommendation.",
        styles["CalloutSV"]
    ))
    story.append(Paragraph("Valuation takeaways", styles["SubTitleSV"]))
    takeaway_rows = [["Area", "Current reading"]]
    if results:
        for method_name, method_result in results.items():
            if isinstance(method_result, dict):
                headline = next((method_result.get(k) for k in (
                    "Equity Value", "Pre-Money Valuation", "Enterprise Value",
                    "Adjusted Pre-Money Valuation"
                ) if method_result.get(k) is not None), None)
                if headline is not None:
                    takeaway_rows.append([method_name, f"Rs {_fmt(headline)} Cr"])
    if len(takeaway_rows) == 1:
        takeaway_rows.append(["Valuation output", "No completed method output supplied"])
    takeaway_rows.append(["Data quality", "User inputs and source evidence should be independently checked"])
    takeaway_rows.append(["Interpretation", "Method-specific valuation bases must be kept distinct"])
    story.append(_table(takeaway_rows, [48*mm, 124*mm]))
    if insights.get("drivers"):
        story.append(Paragraph("Value drivers to monitor", styles["SubTitleSV"]))
        for driver in insights["drivers"]:
            story.append(Paragraph("• " + _p(driver), styles["BodySV"]))
    if insights.get("flags"):
        story.append(Paragraph("Priority diligence actions", styles["SubTitleSV"]))
        for flag in insights["flags"]:
            story.append(Paragraph(
                f"• <b>{_p(flag.get('title', 'Review item'))}:</b> {_p(flag.get('detail', ''))}",
                styles["BodySV"]
            ))
    for warning in report.get("Warnings", []) or []:
        story.append(Paragraph(f"• {_p(warning)}", styles["BodySV"]))

    story.append(PageBreak())
    story.append(Spacer(1, 22*mm))
    story.append(Paragraph("Project credits", styles["ReportTitle"]))
    story.append(Paragraph("Academic project by Study Group 11, IIM Shillong", styles["BodySV"]))
    story.append(Spacer(1, 7*mm))
    members = [
        "Gawali Mayur Milind",
        "Jayanth P Talkad",
        "Dhvaritha Ravisankar",
        "K.Guru Krishna Sathwik",
        "Shivangi Prakash",
    ]
    credit_lines = "<br/>".join(escape(member) for member in members)
    credits_style = ParagraphStyle(
        "CreditLinesSV", parent=styles["CreditSV"], fontSize=10.5,
        leading=15*mm, spaceBefore=0, spaceAfter=0
    )
    story.append(Paragraph(credit_lines, credits_style))
    story.append(Spacer(1, 5*mm))
    story.append(Paragraph("IIM Shillong, Umsawli, Shillong, Meghalaya, India", styles["CreditSV"]))
    story.append(Spacer(1, 8*mm))
    story.append(Paragraph(
        "startupsVAL is an academic decision-support prototype. All calculations depend on the accuracy "
        "and completeness of user-supplied inputs and verified source data.",
        styles["SmallSV"]
    ))

    # Switch to the supplied white interior background after the cover page.
    story.insert(8, NextPageTemplate("Interior"))
    doc.build(story)
    return buffer.getvalue()
