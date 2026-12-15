"""Deterministic scenario and sensitivity calculations for startupsVAL.

All monetary values are INR crore. This module contains no AI-generated
financial calculations; it calls the existing Python valuation functions.
"""
from __future__ import annotations
from typing import Any

from valuation_engine import (
    revenue_multiple_valuation,
    vc_method,
    dcf_valuation,
    dcf_sensitivity_analysis,
)


def _finite_number(value: Any, label: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be numeric.")
    if not __import__("math").isfinite(number):
        raise ValueError(f"{label} must be a finite number.")
    return number


def calculate_operating_scenario(
    base_revenue: float,
    revenue_growth_pct: float,
    ev_revenue_multiple: float,
    debt: float,
    cash: float,
    investment_amount: float,
    exit_equity_value: float,
    investment_years: int,
    required_irr_pct: float,
    dilution_pct: float,
) -> dict:
    """Calculate revenue-multiple equity value and VC pre-money value.

    Revenue is grown for one scenario period. VC exit value is supplied
    separately by the user; it is not automatically inferred from revenue.
    """
    base_revenue = _finite_number(base_revenue, "Base revenue")
    growth = _finite_number(revenue_growth_pct, "Revenue growth")
    multiple = _finite_number(ev_revenue_multiple, "EV/Revenue multiple")
    debt = _finite_number(debt, "Debt")
    cash = _finite_number(cash, "Cash")
    if base_revenue < 0 or debt < 0 or cash < 0:
        raise ValueError("Revenue, debt and cash cannot be negative.")
    if growth <= -100:
        raise ValueError("Revenue growth must be greater than -100%.")
    if multiple <= 0:
        raise ValueError("EV/Revenue multiple must be positive.")

    scenario_revenue = base_revenue * (1 + growth / 100)
    revenue_result = revenue_multiple_valuation(
        scenario_revenue, multiple, debt, cash
    )
    vc_result = None
    if investment_amount and exit_equity_value:
        vc_result = vc_method(
            exit_equity_value=_finite_number(exit_equity_value, "Exit equity value"),
            investment_years=int(investment_years),
            required_irr=_finite_number(required_irr_pct, "Required IRR"),
            investment_amount=_finite_number(investment_amount, "Investment amount"),
            dilution=_finite_number(dilution_pct, "Future dilution"),
        )
    return {
        "Scenario revenue (₹ Cr)": round(scenario_revenue, 4),
        "Revenue growth (%)": growth,
        "EV/Revenue (x)": multiple,
        "Enterprise value (₹ Cr)": revenue_result["Enterprise Value"],
        "Equity value (₹ Cr)": revenue_result["Equity Value"],
        "VC pre-money (₹ Cr)": vc_result["Pre-Money Valuation"] if vc_result else None,
        "VC post-money (₹ Cr)": vc_result["Post-Money Valuation"] if vc_result else None,
        "VC initial ownership (%)": vc_result["Initial Ownership (%)"] if vc_result else None,
    }


def calculate_dcf_sensitivity(
    fcff_forecast: list[float],
    wacc_pct: float,
    perpetual_growth_pct: float,
    debt: float,
    cash: float,
) -> dict:
    """Calculate DCF value and a 3x3 WACC/perpetual-growth sensitivity grid."""
    forecast = [_finite_number(x, f"Year {i} FCFF") for i, x in enumerate(fcff_forecast, 1)]
    wacc = _finite_number(wacc_pct, "WACC")
    growth = _finite_number(perpetual_growth_pct, "Perpetual growth")
    if len(forecast) < 2:
        raise ValueError("Enter at least two annual FCFF forecast values.")
    if forecast[-1] <= 0:
        raise ValueError("Final-year FCFF must be positive for the terminal value.")
    if wacc <= 0 or wacc > 100 or growth <= -100 or wacc <= growth:
        raise ValueError("WACC must be positive and greater than perpetual growth.")

    base = dcf_valuation(forecast, wacc, growth, debt, cash)
    wacc_values = [round(wacc - 2, 4), round(wacc, 4), round(wacc + 2, 4)]
    # Keep the sensitivity grid economically valid for every combination.
    growth_values = [round(growth - 1, 4), round(growth, 4), round(growth + 1, 4)]
    if min(wacc_values) <= max(growth_values):
        # Narrow the growth range rather than silently using invalid combinations.
        growth_values = [round(growth - 0.5, 4), round(growth, 4), round(growth + 0.5, 4)]
    if min(wacc_values) <= max(growth_values):
        raise ValueError("The selected WACC is too close to perpetual growth for a 3x3 sensitivity grid. Increase WACC or reduce growth.")
    sensitivity = dcf_sensitivity_analysis(
        forecast, wacc_values, growth_values, debt, cash
    )
    return {
        "base_case": base,
        "wacc_values": wacc_values,
        "growth_values": growth_values,
        "sensitivity": sensitivity,
    }
