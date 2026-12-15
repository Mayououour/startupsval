"""Deterministic interpretation layer for startupsVAL.
All monetary values are INR crore. This module interprets existing engine outputs;
it does not calculate or alter valuation results.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def build_valuation_insights(report: Dict[str, Any], assessment: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Create auditable, rule-based insights from the valuation report."""
    assessment = assessment or {}
    results = report.get("Valuation Results", {}) or {}
    methods: List[Dict[str, Any]] = []
    drivers: List[str] = []
    flags: List[Dict[str, str]] = []
    method_explanations: List[Dict[str, str]] = []

    revenue = results.get("Revenue Multiples")
    if revenue:
        value = _num(revenue.get("Equity Value"))
        methods.append({
            "method": "Revenue Multiple",
            "value_inr_cr": round(value, 2),
            "valuation_basis": "Equity value",
            "what_it_measures": "Applies an EV/Revenue multiple to current revenue, then adjusts enterprise value for debt and cash.",
            "main_driver": f"Revenue of ₹{_num(revenue.get('Revenue')):,.2f} Cr and a supplied multiple of {_num(revenue.get('EV/Revenue Multiple')):.2f}x."
        })
        drivers.append(
            f"The Revenue Multiple result is driven directly by the supplied revenue of ₹{_num(revenue.get('Revenue')):,.2f} Cr and EV/Revenue multiple of {_num(revenue.get('EV/Revenue Multiple')):.2f}x. A different peer multiple changes enterprise value proportionately."
        )
        ev = _num(revenue.get("Enterprise Value"))
        debt = _num(revenue.get("Debt"))
        cash = _num(revenue.get("Cash"))
        if ev > 0 and abs(cash - debt) / ev >= 0.20:
            flags.append({
                "level": "Review",
                "title": "Debt and cash materially affect equity value",
                "detail": f"Net cash/debt adjustment is ₹{cash-debt:,.2f} Cr, equal to at least 20% of enterprise value. Confirm that debt and cash are measured on the valuation date."
            })

    vc = results.get("VC Method")
    if vc:
        value = _num(vc.get("Pre-Money Valuation"))
        methods.append({
            "method": "VC Method",
            "value_inr_cr": round(value, 2),
            "valuation_basis": "Pre-money valuation",
            "what_it_measures": "Back-solves the entry valuation and investor ownership required to meet a target return at an assumed exit, after future dilution.",
            "main_driver": f"Investment ₹{_num(vc.get('Investment Amount')):,.2f} Cr, target IRR {_num(vc.get('Required IRR (%)')):.1f}%, {_num(vc.get('Investment Period')):.0f}-year horizon and assumed exit equity value ₹{_num(vc.get('Exit Equity Value')):,.2f} Cr."
        })
        drivers.append(
            f"The VC result is particularly sensitive to the target IRR ({_num(vc.get('Required IRR (%)')):.1f}%), exit horizon ({_num(vc.get('Investment Period')):.0f} years), assumed exit equity value (₹{_num(vc.get('Exit Equity Value')):,.2f} Cr) and future dilution ({_num(vc.get('Future Dilution (%)')):.1f}%). A higher target return or greater dilution generally reduces the entry valuation supported by the same exit assumptions."
        )
        ownership = _num(vc.get("Initial Ownership (%)"))
        if ownership > 50:
            flags.append({
                "level": "High",
                "title": "VC method implies majority investor ownership",
                "detail": f"The investor would require approximately {ownership:.2f}% ownership at entry under the assumptions. This may be commercially difficult and should trigger review of the proposed investment, exit value, return hurdle and dilution assumptions."
            })
        elif ownership > 30:
            flags.append({
                "level": "Review",
                "title": "VC method implies substantial investor ownership",
                "detail": f"The investor would require approximately {ownership:.2f}% ownership at entry. Assess whether this is consistent with the round size, bargaining position and expected future financing."
            })
        if _num(vc.get("Actual Expected IRR (%)")) + 0.05 < _num(vc.get("Required IRR (%)")):
            flags.append({
                "level": "High",
                "title": "Calculated return is below the target hurdle",
                "detail": "Recheck the exit proceeds, ownership and dilution calculations before relying on this VC result."
            })

    dcf = results.get("DCF")
    if dcf:
        value = _num(dcf.get("Equity Value"))
        methods.append({
            "method": "DCF / FCFF",
            "value_inr_cr": round(value, 2),
            "valuation_basis": "Equity value",
            "what_it_measures": "Discounts forecast free cash flow to the firm and terminal value, then adjusts enterprise value for debt and cash.",
            "main_driver": "Forecast FCFF, WACC, perpetual growth, and the share of value represented by terminal value."
        })
        pv_terminal = _num(dcf.get("PV of Terminal Value"))
        ev = _num(dcf.get("Enterprise Value"))
        if ev > 0:
            terminal_share = pv_terminal / ev * 100
            drivers.append(f"The present value of terminal value represents approximately {terminal_share:.1f}% of DCF enterprise value. The DCF result therefore {'depends heavily' if terminal_share >= 70 else 'also depends'} on assumptions beyond the explicit forecast period.")
            if terminal_share >= 80:
                flags.append({
                    "level": "Review",
                    "title": "DCF is highly dependent on terminal value",
                    "detail": f"Approximately {terminal_share:.1f}% of enterprise value comes from the present value of terminal value. Carefully validate WACC, perpetual growth and the final forecast-year FCFF."
                })

    score = results.get("Scorecard")
    if score:
        value = _num(score.get("Adjusted Pre-Money Valuation"))
        methods.append({
            "method": "Scorecard",
            "value_inr_cr": round(value, 2),
            "valuation_basis": "Pre-money valuation",
            "what_it_measures": "Adjusts a benchmark startup valuation using weighted qualitative factor scores.",
            "main_driver": f"Benchmark valuation ₹{_num(score.get('Benchmark Valuation')):,.2f} Cr and total adjustment factor {_num(score.get('Total Adjustment Factor')):.4f}."
        })
        drivers.append("The Scorecard result depends on the selected benchmark and subjective factor scores/weights. Document the source of the benchmark and the rationale for each factor score.")

    # These outputs all represent an equity-value indication before a new investment,
    # but their methods and assumptions differ. Keep the original basis labels visible.
    values = [m["value_inr_cr"] for m in methods if m["value_inr_cr"] > 0]
    comparison = None
    if len(values) >= 2:
        low, high = min(values), max(values)
        ratio = high / low if low > 0 else None
        comparison = {
            "lowest_indication_inr_cr": round(low, 2),
            "highest_indication_inr_cr": round(high, 2),
            "spread_inr_cr": round(high - low, 2),
            "highest_to_lowest_ratio": round(ratio, 2) if ratio is not None else None,
            "interpretation": (
                f"The highest method indication is {ratio:.1f} times the lowest. This is a measure of disagreement between model outputs, not a statistical confidence interval or a verified market valuation range. Investigate differences in method assumptions, timing, risk and inputs before selecting a negotiating reference."
                if ratio is not None and ratio >= 2
                else "The method indications are relatively close in magnitude, but they still reflect different methodologies and assumptions. They should not be averaged without a defensible rationale."
            )
        }
    elif len(values) == 1:
        comparison = {
            "lowest_indication_inr_cr": round(values[0], 2),
            "highest_indication_inr_cr": round(values[0], 2),
            "spread_inr_cr": 0.0,
            "highest_to_lowest_ratio": 1.0,
            "interpretation": "Only one valuation method completed. There is no cross-method comparison; this output should not be described as a valuation range."
        }

    if len(methods) >= 2:
        method_names = ", ".join(m["method"] for m in methods)
        method_explanations.append({
            "title": "Why methods can disagree",
            "detail": f"{method_names} answer different questions. Revenue multiples use current revenue and a market multiple; the VC method works backwards from an investor's target return and an assumed exit; DCF values forecast cash flows; Scorecard adjusts a benchmark using qualitative factors. Differences are expected when assumptions, risk perspectives and time horizons differ."
        })

    missing = assessment.get("missing_information", []) or []
    if missing:
        flags.append({
            "level": "Diligence",
            "title": "Additional diligence information identified",
            "detail": "The AI assessment identified: " + "; ".join(str(x) for x in missing[:8]) + ". These items are diligence prompts and are not automatically included in the current formulas."
        })

    if not flags:
        flags.append({
            "level": "Information",
            "title": "No rule-based warning triggered",
            "detail": "This does not mean the assumptions are verified or the valuation is reliable. Review source data, peer selection and forecast support."
        })

    return {
        "methods": methods,
        "comparison": comparison,
        "drivers": drivers,
        "method_explanations": method_explanations,
        "flags": flags,
        "limitations": [
            "Method outputs are model indications, not a statistically derived confidence interval.",
            "The comparison assumes the outputs are being considered as current equity-value indications before a new investment; retain the method-specific basis labels.",
            "AI-identified operating metrics are diligence prompts unless they are explicit inputs to a valuation formula.",
            "Inputs and market multiples are user-supplied unless a source is explicitly documented."
        ]
    }


def generate_ai_interpretation(client: Any, insights: Dict[str, Any], assessment: Dict[str, Any]) -> str:
    """Generate narrative commentary from already-calculated insights; never calculate values."""
    payload = {"insights": insights, "business_assessment": {
        "industry": assessment.get("industry"),
        "business_model": assessment.get("business_model"),
        "stage": assessment.get("stage"),
        "reasoning": assessment.get("reasoning"),
    }}
    prompt = f"""
You are an investment research analyst writing a concise, balanced interpretation for a startup valuation report.
Use ONLY the supplied JSON. Do not calculate, alter, infer or invent any financial number, market multiple, comparable company, fact or source.
Do not call outputs a fair value, confidence interval, or verified market valuation. Preserve each method's valuation basis labels.
Explain what the results suggest, why methods differ, the key assumptions, and what should be validated next.
If the data is insufficient, say so. Separate facts in the supplied data from interpretation.
Return 3 short sections with headings: Overall reading, What drives the difference, What to validate next.

SUPPLIED DATA:
{json.dumps(payload, ensure_ascii=False, default=str)}
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return (getattr(response, "text", "") or "").strip()
