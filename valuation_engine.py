from typing import Any


# ==========================================
# STARTUPVAL - FINANCIAL ENGINE
# Module 0: Common Financial Utilities
# All monetary values are in INR Crores
# ==========================================

def equity_value(ev, debt, cash):
    """
    Convert Enterprise Value into Equity Value.
    EV - Debt + Cash
    """
    if min(ev, debt, cash) < 0:
        raise ValueError("Values cannot be negative.")

    return ev - debt + cash


def calculate_post_money(pre_money, investment):
    """
    Calculate Post-Money Valuation.
    """
    if pre_money < 0 or investment < 0:
        raise ValueError("Values cannot be negative.")

    return pre_money + investment


def calculate_pre_money(post_money, investment):
    """
    Calculate Pre-Money Valuation.
    """
    if post_money < 0 or investment < 0:
        raise ValueError("Values cannot be negative.")

    if investment > post_money:
        raise ValueError("Investment cannot exceed post-money valuation.")

    return post_money - investment


def investor_ownership(investment, post_money):
    """
    Calculate investor ownership percentage.
    """
    if investment < 0 or post_money <= 0:
        raise ValueError("Invalid investment or valuation.")

    if investment > post_money:
        raise ValueError("Investment cannot exceed post-money valuation.")

    return (investment / post_money) * 100


# ==========================================
# STARTUPVAL - MODULE 1
# REVENUE MULTIPLE VALUATION
# All monetary values in INR Crores
# ==========================================

def revenue_multiple_valuation(
    revenue,
    revenue_multiple,
    debt,
    cash
):
    """
    Calculate startup valuation using EV/Revenue.

    Step 1: Calculate Enterprise Value
    Step 2: Calculate Equity Value
    """

    # Input validation
    if revenue < 0:
        raise ValueError("Revenue cannot be negative.")

    if revenue_multiple <= 0:
        raise ValueError("Revenue multiple must be positive.")

    if debt < 0 or cash < 0:
        raise ValueError("Debt and cash cannot be negative.")

    # Step 1: Enterprise Value
    enterprise_value = revenue * revenue_multiple

    # Step 2: Equity Value
    equity = equity_value(
        enterprise_value,
        debt,
        cash
    )

    # Return all important results
    return {
        "Revenue": revenue,
        "EV/Revenue Multiple": revenue_multiple,
        "Enterprise Value": round(enterprise_value, 2),
        "Debt": debt,
        "Cash": cash,
        "Equity Value": round(equity, 2)
    }


# ==========================================
# STARTUPVAL - MODULE 2
# SCORECARD VALUATION METHOD
# All monetary values in INR Crores
# ==========================================

def scorecard_valuation(benchmark_valuation, factors, weights):
    """
    Estimate pre-money valuation using Scorecard Method.

    benchmark_valuation: Comparable startup benchmark (₹ Cr)
    factors: Relative scores expressed as percentages
    weights: Factor weights expressed as decimals
    """

    # Input validation
    if benchmark_valuation <= 0:
        raise ValueError("Benchmark valuation must be positive.")

    if set(factors.keys()) != set(weights.keys()):
        raise ValueError("Factors and weights must have matching keys.")

    if any(score < 0 for score in factors.values()):
        raise ValueError("Factor scores cannot be negative.")

    if any(weight < 0 for weight in weights.values()):
        raise ValueError("Weights cannot be negative.")

    if abs(sum(weights.values()) - 1.0) > 0.000001:
        raise ValueError("Weights must add up to 1 (100%).")

    # Calculate weighted score
    weighted_scores = {}

    for factor in factors:
        weighted_scores[factor] = (
            weights[factor] * factors[factor]
        )

    total_adjustment = sum(weighted_scores.values())

    # Calculate adjusted valuation
    adjusted_valuation = (
        benchmark_valuation * total_adjustment
    )

    return {
        "Benchmark Valuation": benchmark_valuation,
        "Weighted Scores": weighted_scores,
        "Total Adjustment Factor": round(total_adjustment, 4),
        "Adjusted Pre-Money Valuation": round(
            adjusted_valuation, 2
        )
    }



# ==========================================
# STARTUPVAL - MODULE 7A
# DILUTION-ADJUSTED VC METHOD
# All monetary values in INR Crores
# ==========================================

def vc_method(
    exit_equity_value,
    investment_years,
    required_irr,
    investment_amount,
    dilution=0
):
    # Input validation
    if exit_equity_value <= 0:
        raise ValueError("Exit value must be positive.")

    if investment_years <= 0:
        raise ValueError("Investment period must be positive.")

    if required_irr <= -100:
        raise ValueError("Invalid IRR.")

    if investment_amount <= 0:
        raise ValueError("Investment must be positive.")

    if not 0 <= dilution < 100:
        raise ValueError("Dilution must be between 0 and 100.")

    irr = required_irr / 100
    dilution_rate = dilution / 100

    # Step 1: Calculate required exit proceeds
    required_exit_proceeds = (
        investment_amount *
        ((1 + irr) ** investment_years)
    )

    # Step 2: Calculate required ownership at exit
    required_exit_ownership = (
        required_exit_proceeds / exit_equity_value
    )

    if required_exit_ownership > 1:
        raise ValueError(
            "Expected exit value cannot support the required return."
        )

    # Step 3: Calculate initial ownership before dilution
    initial_ownership = (
        required_exit_ownership / (1 - dilution_rate)
    )

    if initial_ownership > 1:
        raise ValueError(
            "Required initial ownership exceeds 100%."
        )

    # Step 4: Calculate post-money valuation
    post_money = investment_amount / initial_ownership

    # Step 5: Calculate pre-money valuation
    pre_money = post_money - investment_amount

    if pre_money < 0:
        raise ValueError(
            "Implied pre-money valuation is negative."
        )

    # Step 6: Verify final ownership and investor return
    final_ownership = initial_ownership * (1 - dilution_rate)

    expected_proceeds = exit_equity_value * final_ownership

    actual_irr = (
        (expected_proceeds / investment_amount)
        ** (1 / investment_years) - 1
    ) * 100

    return {
        "Exit Equity Value": round(exit_equity_value, 2),
        "Investment Amount": round(investment_amount, 2),
        "Required IRR (%)": required_irr,
        "Investment Period": investment_years,
        "Future Dilution (%)": dilution,
        "Required Exit Proceeds": round(required_exit_proceeds, 2),
        "Initial Ownership (%)": round(initial_ownership * 100, 2),
        "Final Ownership (%)": round(final_ownership * 100, 2),
        "Post-Money Valuation": round(post_money, 2),
        "Pre-Money Valuation": round(pre_money, 2),
        "Expected Exit Proceeds": round(expected_proceeds, 2),
        "Actual Expected IRR (%)": round(actual_irr, 2)
    }


# ==========================================
# STARTUPVAL - MODULE 4A
# FREE CASH FLOW TO FIRM (FCFF)
# All monetary values in INR Crores
# ==========================================

def calculate_fcff(
    ebit,
    tax_rate,
    depreciation,
    capex,
    change_nwc
):
    """
    Calculate Free Cash Flow to Firm.

    FCFF = EBIT(1-T) + D&A - CapEx - Change in NWC
    """

    if not 0 <= tax_rate <= 100:
        raise ValueError("Tax rate must be between 0 and 100.")

    if min(depreciation, capex, change_nwc) < 0:
        raise ValueError("D&A, CapEx and change in NWC cannot be negative.")

    tax = tax_rate / 100

    nopat = ebit * (1 - tax)

    fcff = (
        nopat
        + depreciation
        - capex
        - change_nwc
    )

    return {
        "EBIT": round(ebit, 2),
        "NOPAT": round(nopat, 2),
        "Depreciation": round(depreciation, 2),
        "CapEx": round(capex, 2),
        "Change in NWC": round(change_nwc, 2),
        "FCFF": round(fcff, 2)
    }


# ==========================================
# STARTUPVAL - MODULE 4B
# DISCOUNTED CASH FLOW VALUATION
# All monetary values in INR Crores
# ==========================================

def dcf_valuation(
    fcff_forecast,
    wacc,
    perpetual_growth,
    debt,
    cash
):

    # INPUT VALIDATION

    if not fcff_forecast:
        raise ValueError("FCFF forecast cannot be empty.")

    if wacc <= 0 or wacc > 100:
        raise ValueError("Invalid WACC.")

    if wacc <= perpetual_growth:
        raise ValueError("WACC must exceed perpetual growth.")

    if fcff_forecast[-1] <= 0:
        raise ValueError(
            "Final year FCFF must be positive."
        )

    if debt < 0 or cash < 0:
        raise ValueError("Debt and cash cannot be negative.")

    if any(not isinstance(x, (int, float)) for x in fcff_forecast):
        raise ValueError("FCFF values must be numeric.")

    # CONVERT PERCENTAGES TO DECIMALS

    wacc_rate = wacc / 100
    growth_rate = perpetual_growth / 100

    # STEP 1: PRESENT VALUE OF FORECAST FCFF

    present_values = []

    for year, fcf in enumerate(fcff_forecast, start=1):

        pv = fcf / ((1 + wacc_rate) ** year)

        present_values.append(pv)

    total_pv_fcff = sum(present_values)

    # STEP 2: TERMINAL VALUE

    final_fcff = fcff_forecast[-1]

    terminal_value = (
        final_fcff * (1 + growth_rate)
        / (wacc_rate - growth_rate)
    )

    # STEP 3: PRESENT VALUE OF TERMINAL VALUE

    years = len(fcff_forecast)

    pv_terminal_value = (
        terminal_value / ((1 + wacc_rate) ** years)
    )

    # STEP 4: ENTERPRISE VALUE

    enterprise_value = (
        total_pv_fcff + pv_terminal_value
    )

    # STEP 5: EQUITY VALUE

    equity = enterprise_value - debt + cash

    return {
        "Yearly FCFF": fcff_forecast,
        "Present Values": [round(x, 2) for x in present_values],
        "PV of Forecast FCFF": round(total_pv_fcff, 2),
        "Terminal Value": round(terminal_value, 2),
        "PV of Terminal Value": round(pv_terminal_value, 2),
        "Enterprise Value": round(enterprise_value, 2),
        "Debt": debt,
        "Cash": cash,
        "Equity Value": round(equity, 2)
    }


# ==========================================
# STARTUPVAL - MODULE 5
# DCF SENSITIVITY ANALYSIS
# All monetary values in INR Crores
# ==========================================

def dcf_sensitivity_analysis(
    fcff_forecast,
    wacc_values,
    growth_values,
    debt,
    cash
):
    """
    Creates a two-variable DCF sensitivity table.

    Variables:
    1. WACC
    2. Perpetual Growth Rate

    Output: Equity Value for each combination.
    """

    if not fcff_forecast:
        raise ValueError("FCFF forecast cannot be empty.")

    if fcff_forecast[-1] <= 0:
        raise ValueError("Final FCFF must be positive.")

    if not wacc_values or not growth_values:
        raise ValueError("WACC and growth lists cannot be empty.")

    if any(not 0 < w <= 100 for w in wacc_values):
        raise ValueError("Invalid WACC values.")

    if any(g <= -100 for g in growth_values):
        raise ValueError("Invalid growth values.")

    if debt < 0 or cash < 0:
        raise ValueError("Debt and cash cannot be negative.")

    # Calculate valuation for every combination

    results = {}

    for wacc in wacc_values:

        results[wacc] = {}

        for growth in growth_values:

            if wacc <= growth:
                raise ValueError(
                    "Every WACC must exceed every growth rate."
                )

            w = wacc / 100
            g = growth / 100

            # PV of projected FCFF
            pv_fcff = sum(
                fcf / ((1 + w) ** year)
                for year, fcf in enumerate(
                    fcff_forecast, start=1
                )
            )

            # Terminal value
            terminal_value = (
                fcff_forecast[-1] * (1 + g)
                / (w - g)
            )

            # PV of terminal value
            pv_terminal = (
                terminal_value
                / ((1 + w) ** len(fcff_forecast))
            )

            # Enterprise Value
            ev = pv_fcff + pv_terminal

            # Equity Value
            equity = ev - debt + cash

            results[wacc][growth] = round(equity, 2)

    return results


# ==========================================
# STARTUPVAL - MODULE 6
# INTEGRATED FINANCIAL VALUATION ENGINE
# All monetary values in INR Crores
# ==========================================

def integrated_valuation(startup, methods=None):

    """
    Central valuation engine.

    Accepts startup financial information,
    selects applicable valuation methods,
    executes them and consolidates results.
    """

    stage = startup["stage"].lower()

    # --------------------------------------
    # STEP 1: RECOMMEND METHODS BY STAGE
    # --------------------------------------

    recommended_methods = {
        "pre-revenue": ["scorecard", "vc"],
        "early-revenue": ["revenue", "vc"],
        "growth": ["revenue", "dcf", "vc"]
    }

    if stage not in recommended_methods:
        raise ValueError("Unknown startup stage.")

    selected_methods = (
        methods if methods is not None
        else recommended_methods[stage]
    )

    valid_methods = {"revenue", "scorecard", "vc", "dcf"}

    if not set(selected_methods).issubset(valid_methods):
        raise ValueError("Unknown valuation method selected.")

    results = {}
    warnings = []
    valuation_points = {}

    # --------------------------------------
    # STEP 2: REVENUE MULTIPLE VALUATION
    # --------------------------------------

    if "revenue" in selected_methods:

        try:
            result = revenue_multiple_valuation(
                revenue=startup["revenue"],
                revenue_multiple=startup["revenue_multiple"],
                debt=startup["debt"],
                cash=startup["cash"]
            )

            results["Revenue Multiples"] = result

            valuation_points["Revenue Multiples"] = (
                result["Equity Value"]
            )

        except (KeyError, ValueError, TypeError) as error:
            warnings.append(
                f"Revenue Multiples skipped: {error}"
            )

    # --------------------------------------
    # STEP 3: SCORECARD VALUATION
    # --------------------------------------

    if "scorecard" in selected_methods:

        try:
            result = scorecard_valuation(
                benchmark_valuation=startup["benchmark_valuation"],
                factors=startup["factors"],
                weights=startup["weights"]
            )

            results["Scorecard"] = result

            valuation_points["Scorecard"] = (
                result["Adjusted Pre-Money Valuation"]
            )

        except (KeyError, ValueError, TypeError) as error:
            warnings.append(
                f"Scorecard skipped: {error}"
            )

    # --------------------------------------
    # STEP 4: VENTURE CAPITAL METHOD
    # --------------------------------------

    if "vc" in selected_methods:

        try:
            result = vc_method(
                exit_equity_value=startup["exit_equity_value"],
                investment_years=startup["investment_years"],
                required_irr=startup["required_irr"],
                investment_amount=startup["investment_amount"],
                dilution=startup.get("dilution", 0)
            )

            results["VC Method"] = result

            valuation_points["VC Method"] = (
                result["Pre-Money Valuation"]
            )

        except (KeyError, ValueError, TypeError) as error:
            warnings.append(
                f"VC Method skipped: {error}"
            )

    # --------------------------------------
    # STEP 5: DCF VALUATION
    # --------------------------------------

    if "dcf" in selected_methods:

        try:
            result = dcf_valuation(
                fcff_forecast=startup["fcff_forecast"],
                wacc=startup["wacc"],
                perpetual_growth=startup["perpetual_growth"],
                debt=startup["debt"],
                cash=startup["cash"]
            )

            results["DCF"] = result

            valuation_points["DCF"] = (
                result["Equity Value"]
            )

        except (KeyError, ValueError, TypeError) as error:
            warnings.append(
                f"DCF skipped: {error}"
            )

    # --------------------------------------
    # STEP 6: CONSOLIDATED VALUATION RANGE
    # --------------------------------------

    if valuation_points:

        lowest_valuation = min(valuation_points.values())
        highest_valuation = max(valuation_points.values())

    else:

        lowest_valuation = None
        highest_valuation = None

        warnings.append(
            "No valuation method could be completed."
        )

    # --------------------------------------
    # STEP 7: FINAL REPORT
    # --------------------------------------

    return {
        "Company": startup["company_name"],
        "Stage": stage,
        "Methods Executed": list(results.keys()),
        "Valuation Results": results,
        "Comparable Equity Valuations": valuation_points,
        "Indicative Valuation Range": {
            "Low": round(lowest_valuation, 2)
            if lowest_valuation is not None else None,

            "High": round(highest_valuation, 2)
            if highest_valuation is not None else None
        },
        "Warnings": warnings
    }


# ==========================================
# STARTUPVAL - MODULE 7B
# STANDARDISED VALUATION REPORT
# ==========================================

def valuation_summary(report):

    print("=" * 50)
    print("       STARTUPVAL - VALUATION REPORT")
    print("=" * 50)

    print("Company:", report["Company"])
    print("Startup Stage:", report["Stage"])

    print("\nMETHOD-WISE VALUATION")

    results = report["Comparable Equity Valuations"]

    if not results:
        print("No valid valuation available.")
    else:
        for method, value in results.items():
            print(f"{method}: ₹{value} Cr")

        print("\nVALUATION SPREAD")

        print("Lowest Method Output:",
              min(results.values()), "Cr")

        print("Highest Method Output:",
              max(results.values()), "Cr")

        print(
            "\nNote: These are different methodology outputs, "
            "not a statistically derived valuation range."
        )

    print("\nWARNINGS")

    if report["Warnings"]:
        for warning in report["Warnings"]:
            print("-", warning)
    else:
        print("No calculation warnings.")

    print("=" * 50)
