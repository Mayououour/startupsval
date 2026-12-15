import copy


# MODULE 9: COMPARABLE COMPANY ANALYSIS

def percentile_value(values, percentile):
    """Calculate a percentile using linear interpolation."""
    values = sorted(values)

    if not values:
        raise ValueError("No values available.")

    if len(values) == 1:
        return values[0]

    position = (len(values) - 1) * percentile
    lower_index = int(position)
    upper_index = min(lower_index + 1, len(values) - 1)
    fraction = position - lower_index

    return (
        values[lower_index] * (1 - fraction)
        + values[upper_index] * fraction
    )


def comparable_company_analysis(comparables, minimum_peers=3):
    """
    Calculate EV/Revenue multiples from supplied comparable-company data.

    Monetary values must use the same currency and unit,
    preferably INR crore for this project.
    """

    if not isinstance(comparables, list) or not comparables:
        raise ValueError("Provide at least one comparable company.")

    valid_peers = []
    excluded_peers = []

    required_fields = [
        "company",
        "enterprise_value",
        "revenue",
        "period",
        "source",
        "source_date",
        "business_model",
        "geography"
    ]

    for peer in comparables:

        missing = [
            field for field in required_fields
            if field not in peer or peer[field] in (None, "")
        ]

        if missing:
            excluded_peers.append({
                "company": peer.get("company", "Unknown"),
                "reason": "Missing: " + ", ".join(missing)
            })
            continue

        try:
            ev = float(peer["enterprise_value"])
            revenue = float(peer["revenue"])
        except (TypeError, ValueError):
            excluded_peers.append({
                "company": peer["company"],
                "reason": "EV and revenue must be numeric."
            })
            continue

        if ev <= 0 or revenue <= 0:
            excluded_peers.append({
                "company": peer["company"],
                "reason": "EV and revenue must be positive."
            })
            continue

        multiple = ev / revenue

        valid_peers.append({
            "Company": peer["company"],
            "Enterprise Value": ev,
            "Revenue": revenue,
            "EV/Revenue": round(multiple, 2),
            "Period": peer["period"],
            "Source": peer["source"],
            "Source Date": peer["source_date"],
            "Business Model": peer["business_model"],
            "Geography": peer["geography"]
        })

    if not valid_peers:
        raise ValueError("No valid comparable companies were found.")

    multiples = [peer["EV/Revenue"] for peer in valid_peers]

    median_multiple = percentile_value(multiples, 0.50)
    lower_quartile = percentile_value(multiples, 0.25)
    upper_quartile = percentile_value(multiples, 0.75)

    warnings = []

    if len(valid_peers) < minimum_peers:
        warnings.append(
            f"Only {len(valid_peers)} valid comparable(s). "
            "Use this benchmark cautiously; more peers are recommended."
        )

    if len(valid_peers) < 4:
        warnings.append(
            "The sample is small. Quartiles may be unstable."
        )

    return {
        "Valid Comparables": valid_peers,
        "Excluded Comparables": excluded_peers,
        "Number of Valid Peers": len(valid_peers),
        "Median EV/Revenue": round(median_multiple, 2),
        "Lower Quartile": round(lower_quartile, 2),
        "Upper Quartile": round(upper_quartile, 2),
        "Warnings": warnings
    }


def apply_comparable_benchmark(
    startup_revenue,
    benchmark,
    debt,
    cash,
    selected_multiple="median"
):
    """Apply a selected comparable multiple to startup revenue."""

    if startup_revenue <= 0:
        raise ValueError("Startup revenue must be positive.")

    if debt < 0 or cash < 0:
        raise ValueError("Debt and cash cannot be negative.")

    if selected_multiple == "median":
        multiple = benchmark["Median EV/Revenue"]
    elif selected_multiple == "lower":
        multiple = benchmark["Lower Quartile"]
    elif selected_multiple == "upper":
        multiple = benchmark["Upper Quartile"]
    else:
        raise ValueError(
            "Select median, lower, or upper."
        )

    enterprise_value = startup_revenue * multiple
    equity_value_result = enterprise_value - debt + cash

    return {
        "Startup Revenue": startup_revenue,
        "Selected Multiple": multiple,
        "Enterprise Value": round(enterprise_value, 2),
        "Debt": debt,
        "Cash": cash,
        "Equity Value": round(equity_value_result, 2)
    }


# MODULE 10: FINANCIAL VALIDATION LAYER

import copy

ALLOWED_METHODS_BY_STAGE = {
    "pre-revenue": ["scorecard", "vc"],
    "early-revenue": ["revenue", "vc"],
    "growth": ["revenue", "dcf", "vc"]
}


def normalize_valuation_method(method):
    """Map natural-language AI labels to the engine's canonical method IDs."""
    raw = str(method or "").strip().lower()
    normalized = " ".join(raw.replace("_", " ").replace("-", " ").split())
    aliases = {
        "scorecard": "scorecard",
        "scorecard method": "scorecard",
        "revenue": "revenue",
        "revenue multiple": "revenue",
        "revenue multiples": "revenue",
        "revenue multiple method": "revenue",
        "revenue multiples method": "revenue",
        "revenue multiples valuation": "revenue",
        "ev revenue multiples": "revenue",
        "ev revenue": "revenue",
        "ev revenue multiple": "revenue",
        "vc": "vc",
        "venture capital": "vc",
        "venture capital method": "vc",
        "venture capital (vc) method": "vc",
        "dcf": "dcf",
        "discounted cash flow": "dcf",
        "discounted cash flow method": "dcf",
        "fcff": "dcf",
        "dcf fcff": "dcf",
    }
    return aliases.get(normalized, normalized)


def validate_valuation_request(
    startup_data,
    requested_methods,
    benchmark=None
):
    """
    Validate startup inputs and AI-recommended valuation methods.
    Returns validated inputs, methods, errors and warnings.
    """

    data = copy.deepcopy(startup_data)
    errors = []
    warnings = []

    # 1. Validate stage
    stage = str(data.get("stage", "")).strip().lower()

    if stage not in ALLOWED_METHODS_BY_STAGE:
        errors.append(
            "Invalid stage. Use pre-revenue, early-revenue or growth."
        )
        return {
            "valid": False,
            "errors": errors,
            "warnings": warnings,
            "data": data,
            "methods": []
        }

    # 2. Validate requested methods
    if not isinstance(requested_methods, list) or not requested_methods:
        errors.append("At least one valuation method must be selected.")
        requested_methods = []

    allowed_methods = ALLOWED_METHODS_BY_STAGE[stage]

    selected_methods = []

    for method in requested_methods:
        method = normalize_valuation_method(method)

        if method not in ["scorecard", "revenue", "vc", "dcf"]:
            warnings.append(f"AI suggested an unrecognised method label ({method}); it was ignored.")
        elif method not in allowed_methods:
            warnings.append(
                f"{method} is not enabled for the {stage} stage."
            )
        elif method not in selected_methods:
            selected_methods.append(method)

    # If AI recommendations are missing or unrecognisable, fall back to
    # stage-appropriate methods. Required-input checks below still apply.
    if not selected_methods:
        selected_methods = list(allowed_methods)
        warnings.append(
            "No usable AI method recommendations were returned; stage-appropriate methods were selected automatically."
        )

    # 3. Validate numeric financial inputs
    numeric_fields = [
        "revenue", "debt", "cash", "benchmark_valuation",
        "revenue_multiple", "exit_equity_value",
        "investment_years", "required_irr",
        "investment_amount", "dilution", "wacc",
        "perpetual_growth"
    ]

    for field in numeric_fields:
        if field in data:
            try:
                value = float(data[field])
                data[field] = value

                if field in [
                    "revenue", "debt", "cash",
                    "benchmark_valuation", "exit_equity_value",
                    "investment_years", "investment_amount"
                ] and value < 0:
                    errors.append(f"{field} cannot be negative.")

            except (TypeError, ValueError):
                errors.append(f"{field} must be numeric.")

    # 4. Apply Module 9 benchmark when revenue multiple is missing
    if "revenue" in selected_methods:
        if "revenue_multiple" not in data and benchmark is not None:
            if benchmark.get("Number of Valid Peers", 0) >= 3:
                data["revenue_multiple"] = (
                    benchmark["Median EV/Revenue"]
                )
                warnings.append(
                    "Revenue multiple sourced from Module 9 "
                    "comparable-company median."
                )
            else:
                errors.append(
                    "Revenue method needs a multiple. "
                    "The comparable benchmark has fewer than 3 valid peers."
                )

    # 5. Method-specific required inputs
    required_inputs = {
        "scorecard": [
            "benchmark_valuation", "factors", "weights"
        ],
        "revenue": [
            "revenue", "revenue_multiple", "debt", "cash"
        ],
        "vc": [
            "exit_equity_value", "investment_years",
            "required_irr", "investment_amount", "dilution"
        ],
        "dcf": [
            "fcff_forecast", "wacc",
            "perpetual_growth", "debt", "cash"
        ]
    }

    for method in selected_methods:
        for field in required_inputs[method]:
            if field not in data or data[field] is None:
                errors.append(
                    f"{method.upper()} method is missing: {field}"
                )

    # 6. Additional financial checks
    if "revenue" in selected_methods:
        if data.get("revenue", 0) <= 0:
            errors.append(
                "Revenue valuation requires positive revenue."
            )

        if data.get("revenue_multiple", 0) <= 0:
            errors.append(
                "Revenue multiple must be positive."
            )

    if "vc" in selected_methods:
        if data.get("investment_years", 0) <= 0:
            errors.append("VC investment years must be positive.")

        if data.get("investment_amount", 0) <= 0:
            errors.append("VC investment amount must be positive.")

        if data.get("exit_equity_value", 0) <= 0:
            errors.append("VC exit equity value must be positive.")

        if data.get("required_irr", -100) <= -100:
            errors.append("Required IRR must be greater than -100%.")

        if not 0 <= data.get("dilution", -1) < 100:
            errors.append("Dilution must be at least 0% and below 100%.")

    if "dcf" in selected_methods:
        forecast = data.get("fcff_forecast", [])

        if not isinstance(forecast, list) or not forecast:
            errors.append("DCF forecast must be a non-empty list.")
        else:
            try:
                forecast = [float(x) for x in forecast]
                data["fcff_forecast"] = forecast

                if forecast[-1] <= 0:
                    errors.append(
                        "DCF terminal-year FCFF must be positive."
                    )

            except (TypeError, ValueError):
                errors.append(
                    "All DCF forecast values must be numeric."
                )

        if "wacc" in data and "perpetual_growth" in data:
            if data["wacc"] <= data["perpetual_growth"]:
                errors.append(
                    "WACC must be greater than perpetual growth."
                )

    if "scorecard" in selected_methods:
        factors = data.get("factors")
        weights = data.get("weights")

        if not isinstance(factors, dict) or not factors:
            errors.append("Scorecard factors must be a non-empty dictionary.")

        if not isinstance(weights, dict) or not weights:
            errors.append("Scorecard weights must be a non-empty dictionary.")
        else:
            try:
                if any(float(w) < 0 for w in weights.values()):
                    errors.append("Scorecard weights cannot be negative.")

                if abs(sum(float(w) for w in weights.values()) - 1) > 0.0001:
                    errors.append("Scorecard weights must sum to 1.")

                if isinstance(factors, dict) and set(factors) != set(weights):
                    errors.append(
                        "Scorecard factors and weights must have matching keys."
                    )

                if isinstance(factors, dict):
                    if any(float(v) < 0 for v in factors.values()):
                        errors.append("Scorecard factor scores cannot be negative.")

            except (TypeError, ValueError):
                errors.append(
                    "Scorecard factors and weights must be numeric."
                )

    if not selected_methods:
        errors.append("No eligible valuation methods remain.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "data": data,
        "methods": selected_methods
    }


# UPDATED MODULE 10: VALIDATED STARTUPVAL AGENT
# Allows available methods to run while skipping incomplete methods.

def startupval_agent_validated(
    description,
    startup_data,
    benchmark=None
):

    # Step 1: Get AI assessment
    assessment = assess_startup_with_ai(description)

    ai_stage = str(
        assessment.get("stage", "")
    ).strip().lower()

    if ai_stage not in ALLOWED_METHODS_BY_STAGE:
        return {
            "status": "REJECTED",
            "reason": "AI returned an invalid startup stage.",
            "AI Assessment": assessment
        }

    # Step 2: Check stage consistency
    financial_inputs = copy.deepcopy(startup_data)

    supplied_stage = str(
        financial_inputs.get("stage", "")
    ).strip().lower()

    if supplied_stage and supplied_stage != ai_stage:
        return {
            "status": "REVIEW REQUIRED",
            "reason": "AI stage and financial input stage do not match.",
            "AI Stage": ai_stage,
            "Financial Input Stage": supplied_stage,
            "AI Assessment": assessment
        }

    financial_inputs["stage"] = ai_stage

    # Step 3: Check required inputs for each method
    required_inputs = {
        "scorecard": [
            "benchmark_valuation", "factors", "weights"
        ],
        "revenue": [
            "revenue", "debt", "cash"
        ],
        "vc": [
            "exit_equity_value", "investment_years",
            "required_irr", "investment_amount", "dilution"
        ],
        "dcf": [
            "fcff_forecast", "wacc",
            "perpetual_growth", "debt", "cash"
        ]
    }

    selected_methods = []
    skipped_methods = []

    allowed_methods = ALLOWED_METHODS_BY_STAGE[ai_stage]

    for method in assessment.get("recommended_methods", []):

        method = str(method).strip().lower()

        if method not in allowed_methods:
            skipped_methods.append(
                f"{method}: Not enabled for {ai_stage} stage."
            )
            continue

        if method not in required_inputs:
            skipped_methods.append(
                f"{method}: Unknown valuation method."
            )
            continue

        missing = [
            field for field in required_inputs[method]
            if field not in financial_inputs
            or financial_inputs[field] is None
        ]

        if missing:
            skipped_methods.append(
                f"{method}: Missing inputs - {', '.join(missing)}"
            )
        else:
            selected_methods.append(method)

    # Step 4: Apply comparable-company benchmark
    if "revenue" in selected_methods:
        if "revenue_multiple" not in financial_inputs:
            if (
                benchmark is not None
                and benchmark.get("Number of Valid Peers", 0) >= 3
            ):
                financial_inputs["revenue_multiple"] = (
                    benchmark["Median EV/Revenue"]
                )
            else:
                selected_methods.remove("revenue")
                skipped_methods.append(
                    "revenue: No valid comparable benchmark or supplied multiple."
                )

    if not selected_methods:
        return {
            "status": "REJECTED",
            "reason": "No valuation methods have sufficient inputs.",
            "AI Assessment": assessment,
            "Skipped Methods": skipped_methods
        }

    # Step 5: Validate the available methods
    validation = validate_valuation_request(
        financial_inputs,
        selected_methods,
        benchmark=benchmark
    )

    if not validation["valid"]:
        return {
            "status": "REJECTED",
            "reason": "Financial validation failed.",
            "AI Assessment": assessment,
            "Validation": validation,
            "Skipped Methods": skipped_methods
        }

    # Step 6: Run financial valuation engine
    report = integrated_valuation(
        validation["data"],
        methods=validation["methods"]
    )

    return {
        "status": "SUCCESS",
        "AI Assessment": assessment,
        "Validation": validation,
        "Skipped Methods": skipped_methods,
        "Financial Results": report
    }
