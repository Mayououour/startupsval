"""Phase 3 comparable-company research for startupsVAL.

AI discovers candidate names only. Financial inputs remain user-entered and
must be supported by public sources before they enter the benchmark.
All monetary values are INR crore unless stated otherwise.
"""
from __future__ import annotations
import json
import time
from typing import Any

SECTOR_FRAMEWORKS = {
    "Software / SaaS": ["ARR and revenue growth", "Gross margin", "Net revenue retention / churn", "Customer concentration", "Recurring vs services revenue"],
    "Fintech": ["Revenue model (net revenue, not payment volume)", "Take rate", "Credit exposure / asset quality where relevant", "Regulatory permissions", "Contribution margin"],
    "Healthcare / Healthtech": ["Revenue mix (services, devices, software)", "Patient / provider volumes", "Gross margin", "Regulatory approvals", "Reimbursement and payer mix"],
    "Consumer / D2C": ["Net sales after discounts and returns", "Gross margin", "Repeat purchase rate", "CAC and contribution margin", "Channel mix"],
    "E-commerce / Marketplaces": ["Net revenue vs GMV", "Take rate", "Order frequency", "Contribution margin", "Fulfilment and logistics intensity"],
    "Manufacturing / Industrials": ["Capacity and utilisation", "Gross / EBITDA margin", "Capex intensity", "Working-capital cycle", "Product and customer mix"],
    "Energy / Climate / Mobility": ["Revenue model and offtake contracts", "Installed capacity / utilisation", "Unit economics", "Capex and project pipeline", "Regulatory and technology risk"],
    "Other / diversified": ["Revenue growth", "Gross margin", "EBITDA margin", "Capital intensity", "Customer and geography mix"],
}

PEER_FIELDS = [
    "Company", "Business model", "Geography", "Enterprise value (₹ Cr)",
    "Revenue (₹ Cr)", "Revenue period", "EV date", "Source URL",
    "Source date", "Verified", "Notes"
]


def sector_framework(industry: str) -> list[str]:
    key = (industry or "").lower()
    if any(x in key for x in ["saas", "software", "enterprise software", "cloud"]):
        return SECTOR_FRAMEWORKS["Software / SaaS"]
    if any(x in key for x in ["fintech", "bank", "payments", "lending", "insurance"]):
        return SECTOR_FRAMEWORKS["Fintech"]
    if any(x in key for x in ["health", "medical", "pharma", "hospital"]):
        return SECTOR_FRAMEWORKS["Healthcare / Healthtech"]
    if any(x in key for x in ["consumer", "d2c", "fmcg", "retail", "food", "beverage"]):
        return SECTOR_FRAMEWORKS["Consumer / D2C"]
    if any(x in key for x in ["e-commerce", "ecommerce", "marketplace"]):
        return SECTOR_FRAMEWORKS["E-commerce / Marketplaces"]
    if any(x in key for x in ["manufact", "industrial", "chemical", "auto", "materials"]):
        return SECTOR_FRAMEWORKS["Manufacturing / Industrials"]
    if any(x in key for x in ["energy", "climate", "clean tech", "mobility", "ev", "solar"]):
        return SECTOR_FRAMEWORKS["Energy / Climate / Mobility"]
    return SECTOR_FRAMEWORKS["Other / diversified"]


def discover_peer_candidates(client: Any, startup_name: str, industry: str,
                             business_model: str, geography: str,
                             description: str, count: int = 3) -> list[dict]:
    """Return at most three candidate names; retry transient Gemini errors."""
    count = max(1, min(int(count), 3))
    prompt = f"""You are assisting a comparable-company research analyst.
Identify up to {count} real companies that may be useful comparable-company candidates.
Target company: {startup_name}
Industry: {industry}
Business model: {business_model}
Primary geography: {geography}
Description: {description}

Return ONLY valid JSON in this schema:
{{"candidates":[{{"company":"name","website":"official website if known, else blank","geography":"main operating geography","business_model":"short description","similarity_rationale":"why it may be comparable","differences_to_check":["..."],"candidate_type":"public company or private company or adjacent reference"}}]}}

Rules: suggest real, identifiable companies only; do not invent names. Do not provide revenue, enterprise value, valuation multiples, funding values, growth rates or any financial figures. Do not claim current status or source verification. Prefer direct operating peers; include adjacent references only if clearly labelled. If unsure, return fewer candidates."""
    last_error = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite", contents=prompt,
                config={"response_mime_type": "application/json"}
            )
            payload = json.loads(response.text or "{}")
            candidates = payload.get("candidates", [])
            return [c for c in candidates if isinstance(c, dict) and c.get("company")][:count]
        except Exception as exc:
            last_error = exc
            msg = str(exc).lower()
            transient = any(x in msg for x in ("503", "unavailable", "429", "resource_exhausted",
                                                "rate limit", "500", "502", "504", "timeout"))
            if not transient or attempt == 2:
                raise
            time.sleep(1.0 * (2 ** attempt))
    raise last_error


def blank_peer(company: str = "", business_model: str = "", geography: str = "") -> dict:
    return {
        "Company": company, "Business model": business_model, "Geography": geography,
        "Enterprise value (₹ Cr)": None, "Revenue (₹ Cr)": None,
        "Revenue period": "", "EV date": "", "Source URL": "",
        "Source date": "", "Verified": False, "Notes": ""
    }


def _similarity_score(target: dict, peer: dict) -> dict:
    """Transparent heuristic score; not a statistical valuation model."""
    target_model = str(target.get("business_model", "")).lower()
    peer_model = str(peer.get("Business model", "")).lower()
    target_geo = str(target.get("geography", "")).lower()
    peer_geo = str(peer.get("Geography", "")).lower()
    model = 0 if not target_model or not peer_model else (35 if target_model == peer_model else 20 if any(w in peer_model for w in target_model.split() if len(w) > 4) else 8)
    geography = 0 if not target_geo or not peer_geo else (20 if target_geo == peer_geo else 12 if "global" in peer_geo or "international" in peer_geo else 5)
    evidence = 20 if bool(peer.get("Verified")) and bool(peer.get("Source URL")) else 0
    period = 10 if peer.get("Revenue period") and peer.get("EV date") else 0
    data = 15 if _positive(peer.get("Enterprise value (₹ Cr)")) and _positive(peer.get("Revenue (₹ Cr)")) else 0
    total = model + geography + evidence + period + data
    return {"Business model fit": model, "Geography fit": geography,
            "Source verification": evidence, "Period alignment evidence": period,
            "Financial data completeness": data, "Comparability score": total}


def _positive(value: Any) -> bool:
    try:
        return float(value) > 0
    except (TypeError, ValueError):
        return False


def evaluate_peer_records(target: dict, rows: list[dict], minimum_peers: int = 3) -> dict:
    """Score all records and calculate multiples only for verified, source-backed peers."""
    scored, eligible, excluded = [], [], []
    for raw in rows:
        peer = dict(raw)
        name = str(peer.get("Company", "")).strip()
        if not name:
            continue
        score = _similarity_score(target, peer)
        row = {**peer, **score}
        scored.append(row)
        reasons = []
        if not peer.get("Verified"):
            reasons.append("Not marked as verified")
        if not str(peer.get("Source URL", "")).strip():
            reasons.append("Source URL missing")
        if not _positive(peer.get("Enterprise value (₹ Cr)")):
            reasons.append("Enterprise value missing or non-positive")
        if not _positive(peer.get("Revenue (₹ Cr)")):
            reasons.append("Revenue missing or non-positive")
        if not str(peer.get("Revenue period", "")).strip():
            reasons.append("Revenue period missing")
        if not str(peer.get("EV date", "")).strip():
            reasons.append("EV date missing")
        if reasons:
            excluded.append({"Company": name, "Reason": "; ".join(reasons), "Comparability score": score["Comparability score"]})
            continue
        ev, rev = float(peer["Enterprise value (₹ Cr)" ]), float(peer["Revenue (₹ Cr)"])
        eligible.append({"Company": name, "Enterprise Value (₹ Cr)": ev,
                         "Revenue (₹ Cr)": rev, "EV/Revenue (x)": round(ev / rev, 2),
                         "Revenue period": peer["Revenue period"], "EV date": peer["EV date"],
                         "Source URL": peer["Source URL"], "Source date": peer.get("Source date", ""),
                         "Comparability score": score["Comparability score"]})

    multiples = [x["EV/Revenue (x)"] for x in eligible]
    def pct(p):
        vals = sorted(multiples)
        if not vals: return None
        pos = (len(vals)-1)*p
        lo, hi = int(pos), min(int(pos)+1, len(vals)-1)
        return round(vals[lo] + (vals[hi]-vals[lo])*(pos-lo), 2)
    warnings = []
    if len(eligible) < minimum_peers:
        warnings.append(f"Only {len(eligible)} verified peer(s) qualify; at least {minimum_peers} are recommended.")
    if len(eligible) < 4 and eligible:
        warnings.append("Small peer sample: quartiles and median may be unstable.")
    if eligible and max(multiples) / min(multiples) >= 5:
        warnings.append("Peer multiples vary widely. Review business mix, margins, growth, capital intensity and EV dates before applying a benchmark.")
    return {"scored_records": scored, "eligible_peers": eligible, "excluded_peers": excluded,
            "peer_count": len(eligible), "median": pct(.5), "lower_quartile": pct(.25),
            "upper_quartile": pct(.75), "warnings": warnings,
            "method_note": "Comparability scores are transparent screening heuristics, not statistical probabilities. EV/Revenue is calculated only for records marked verified with a source URL and required financial fields."}


def apply_peer_multiple(startup_revenue: float, benchmark: dict, selection: str,
                        debt: float = 0, cash: float = 0) -> dict:
    if startup_revenue <= 0: raise ValueError("Startup revenue must be positive.")
    if debt < 0 or cash < 0: raise ValueError("Debt and cash cannot be negative.")
    key = {"Median": "median", "Lower quartile": "lower_quartile", "Upper quartile": "upper_quartile"}.get(selection)
    if not key or benchmark.get(key) is None: raise ValueError("No verified peer benchmark is available for this selection.")
    multiple = float(benchmark[key]); ev = startup_revenue * multiple
    return {"Selected benchmark": selection, "EV/Revenue (x)": multiple,
            "Enterprise value (₹ Cr)": round(ev, 2), "Equity value (₹ Cr)": round(ev-debt+cash, 2),
            "Debt (₹ Cr)": debt, "Cash (₹ Cr)": cash}
