import json
import streamlit as st
import pandas as pd
from google import genai
from ai_engine import assess_startup_with_ai
from valuation_engine import integrated_valuation
from validation import validate_valuation_request

st.set_page_config(page_title="StartupVal | Valuation Dashboard", page_icon="📊", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.7rem; padding-bottom: 2.5rem; max-width: 1440px;}
[data-testid="stMetric"] {background: #171f2d; border: 1px solid #29364a; padding: 16px 18px; border-radius: 12px;}
[data-testid="stMetricLabel"] p {font-size: .88rem; color: #aebbd0;}
[data-testid="stMetricValue"] {font-size: 1.8rem;}
section[data-testid="stSidebar"] {border-right: 1px solid #29364a;}
div.stButton > button[kind="primary"] {border-radius: 9px; min-height: 3rem; font-weight: 650;}
.small-note {color: #9aa9bd; font-size: .88rem;}
</style>
""", unsafe_allow_html=True)

st.title("📊 StartupVal")
st.caption("AI-assisted startup valuation | Financial calculations powered by a deterministic valuation engine")
st.info("StartupVal provides indicative decision-support estimates. Outputs depend on the assumptions and inputs supplied; they are not investment recommendations.")

with st.sidebar:
    st.header("Startup profile")
    startup_name = st.text_input("Startup name", "FlowTech")
    industry = st.selectbox("Industry", ["B2B SaaS", "Fintech", "Healthcare", "Consumer Technology", "E-commerce", "Manufacturing", "Clean Technology", "Other"])
    stage = st.selectbox("Startup stage", ["pre-revenue", "early-revenue", "growth"], index=1)
    description = st.text_area("Describe the startup", "FlowTech is a B2B SaaS startup providing workflow automation solutions to small and medium-sized businesses in India. It generates recurring subscription revenue and is looking to raise funds to expand its customer base.", height=180)
    st.markdown("---")
    st.caption("All financial amounts are in ₹ crore unless stated otherwise.")

st.subheader("Financial assumptions")
st.caption("Enter the financial inputs available to you. StartupVal will validate the inputs required by the methods recommended by the AI assessment.")

c1, c2, c3 = st.columns(3)
with c1:
    revenue = st.number_input("Annual revenue (₹ Cr)", min_value=0.0, value=10.0, step=0.5)
    debt = st.number_input("Total debt (₹ Cr)", min_value=0.0, value=1.0, step=0.5)
with c2:
    cash = st.number_input("Cash and equivalents (₹ Cr)", min_value=0.0, value=2.0, step=0.5)
    revenue_multiple = st.number_input("EV / Revenue multiple (x)", min_value=0.0, value=5.0, step=0.5, help="Use a multiple supported by comparable-company research. This is not automatically sourced by the current prototype.")
with c3:
    investment_amount = st.number_input("Proposed investment (₹ Cr)", min_value=0.0, value=5.0, step=0.5)
    exit_equity_value = st.number_input("Assumed exit equity value (₹ Cr)", min_value=0.0, value=50.0, step=1.0)

c4, c5, c6 = st.columns(3)
with c4:
    investment_years = st.number_input("Exit horizon (years)", min_value=1, value=5, step=1)
with c5:
    required_irr = st.number_input("Investor required IRR (%)", min_value=0.0, value=35.0, step=1.0)
with c6:
    dilution = st.number_input("Expected future dilution (%)", min_value=0.0, max_value=99.0, value=20.0, step=1.0)

analyse = st.button("Analyse startup", type="primary", use_container_width=True)

if analyse:
    if not startup_name.strip():
        st.error("Please enter the startup name.")
    elif not description.strip():
        st.error("Please describe the startup.")
    elif not st.secrets.get("GEMINI_API_KEY"):
        st.error("Gemini API key is not configured in Streamlit Secrets.")
    else:
        try:
            client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
            with st.spinner("Assessing the startup and calculating valuations..."):
                assessment = assess_startup_with_ai(description, client)

            st.markdown("---")
            st.header("1. AI startup assessment")
            a1, a2, a3 = st.columns(3)
            a1.metric("Industry identified", assessment.get("industry", industry))
            a2.metric("Business model", assessment.get("business_model", "Not identified"))
            a3.metric("AI-assessed stage", assessment.get("stage", "Not identified"))
            st.markdown("**Why these methods?**")
            st.write(assessment.get("reasoning", "No explanation was returned."))
            st.caption(f"AI confidence: {assessment.get('confidence', 'Not provided')}")

            ai_stage = str(assessment.get("stage", "")).strip().lower()
            if ai_stage != stage:
                st.warning(f"The selected stage is **{stage}**, while the AI classified this startup as **{ai_stage or 'unknown'}**. Please reconcile the stage in the sidebar and run the analysis again. Financial calculations have not been run.")
            else:
                data = {
                    "company_name": startup_name.strip(), "stage": stage,
                    "revenue": revenue, "revenue_multiple": revenue_multiple,
                    "debt": debt, "cash": cash,
                    "investment_amount": investment_amount,
                    "exit_equity_value": exit_equity_value,
                    "investment_years": investment_years,
                    "required_irr": required_irr, "dilution": dilution
                }
                validation = validate_valuation_request(data, assessment.get("recommended_methods", []))
                st.markdown("---")
                st.header("2. Input validation")
                if validation.get("valid"):
                    st.success("The inputs required by the recommended methods passed validation.")
                else:
                    st.error("The valuation could not be completed because some required inputs did not pass validation.")
                    for item in validation.get("errors", []):
                        st.write(f"• {item}")
                for warning in validation.get("warnings", []):
                    st.warning(warning)

                if validation.get("valid"):
                    report = integrated_valuation(validation["data"], methods=validation["methods"])
                    results = report.get("Valuation Results", {})
                    st.markdown("---")
                    st.header("3. Valuation dashboard")
                    st.caption(f"{report.get('Company', startup_name)} · {report.get('Stage', stage)} · Currency: INR")

                    revenue_result = results.get("Revenue Multiples")
                    vc_result = results.get("VC Method")
                    dcf_result = results.get("DCF")
                    score_result = results.get("Scorecard")

                    # Separate valuation concepts: do not imply these are directly comparable.
                    metric_cols = st.columns(3)
                    if revenue_result:
                        metric_cols[0].metric("Revenue method · Equity value", f"₹{revenue_result['Equity Value']:,.2f} Cr", f"EV ₹{revenue_result['Enterprise Value']:,.2f} Cr")
                    if vc_result:
                        metric_cols[1].metric("VC method · Pre-money", f"₹{vc_result['Pre-Money Valuation']:,.2f} Cr", f"Post-money ₹{vc_result['Post-Money Valuation']:,.2f} Cr")
                    if dcf_result:
                        metric_cols[2].metric("DCF · Equity value", f"₹{dcf_result.get('Equity Value', 0):,.2f} Cr")
                    if score_result:
                        st.metric("Scorecard · Adjusted pre-money valuation", f"₹{score_result['Adjusted Pre-Money Valuation']:,.2f} Cr")

                    st.subheader("Valuation method breakdown")
                    if revenue_result:
                        with st.expander("Revenue Multiple Method", expanded=True):
                            r1, r2, r3 = st.columns(3)
                            r1.metric("Revenue", f"₹{revenue_result['Revenue']:,.2f} Cr")
                            r2.metric("EV / Revenue", f"{revenue_result['EV/Revenue Multiple']:,.2f}x")
                            r3.metric("Enterprise value", f"₹{revenue_result['Enterprise Value']:,.2f} Cr")
                            st.write("**Equity value bridge**")
                            st.dataframe(pd.DataFrame({"Component": ["Enterprise value", "Less: Debt", "Add: Cash", "Equity value"], "Amount (₹ Cr)": [revenue_result["Enterprise Value"], -revenue_result["Debt"], revenue_result["Cash"], revenue_result["Equity Value"]]}), hide_index=True, use_container_width=True)
                            st.caption("Formula: Enterprise Value = Revenue × EV/Revenue multiple. Equity Value = Enterprise Value − Debt + Cash.")
                    if vc_result:
                        with st.expander("Venture Capital (VC) Method", expanded=True):
                            v1, v2, v3 = st.columns(3)
                            v1.metric("Required exit proceeds", f"₹{vc_result['Required Exit Proceeds']:,.2f} Cr")
                            v2.metric("Initial ownership", f"{vc_result['Initial Ownership (%)']:,.2f}%")
                            v3.metric("Final ownership after dilution", f"{vc_result['Final Ownership (%)']:,.2f}%")
                            st.dataframe(pd.DataFrame({"VC method output": ["Assumed exit equity value", "Investment amount", "Target IRR", "Investment period", "Future dilution", "Required exit proceeds", "Initial ownership", "Final ownership", "Post-money valuation", "Pre-money valuation", "Expected exit proceeds", "Actual expected IRR"], "Value": [f"₹{vc_result['Exit Equity Value']:,.2f} Cr", f"₹{vc_result['Investment Amount']:,.2f} Cr", f"{vc_result['Required IRR (%)']:,.2f}%", f"{vc_result['Investment Period']} years", f"{vc_result['Future Dilution (%)']:,.2f}%", f"₹{vc_result['Required Exit Proceeds']:,.2f} Cr", f"{vc_result['Initial Ownership (%)']:,.2f}%", f"{vc_result['Final Ownership (%)']:,.2f}%", f"₹{vc_result['Post-Money Valuation']:,.2f} Cr", f"₹{vc_result['Pre-Money Valuation']:,.2f} Cr", f"₹{vc_result['Expected Exit Proceeds']:,.2f} Cr", f"{vc_result['Actual Expected IRR (%)']:,.2f}%"]}), hide_index=True, use_container_width=True)
                            st.caption("The VC method estimates the ownership and entry valuation needed to meet the investor's target return under the assumed exit scenario.")
                    if dcf_result:
                        with st.expander("Discounted Cash Flow (DCF) Method"):
                            st.json(dcf_result)
                    if score_result:
                        with st.expander("Scorecard Method"):
                            st.json(score_result)

                    st.subheader("How to interpret these outputs")
                    if revenue_result and vc_result:
                        st.warning("These figures are not a single valuation range: the Revenue Multiple method reports equity value, while the VC method reports pre-money valuation. They use different valuation perspectives and assumptions, so do not treat the gap as a statistical confidence interval or average the two figures.")
                        st.write(f"The Revenue Multiple method estimates equity value at **₹{revenue_result['Equity Value']:,.2f} Cr**, based on the supplied revenue and {revenue_result['EV/Revenue Multiple']:,.2f}x multiple. The VC method implies a pre-money valuation of **₹{vc_result['Pre-Money Valuation']:,.2f} Cr**, given the proposed investment, target IRR, exit value, time horizon and dilution assumptions.")
                        st.caption("Visual comparison only — the bars represent different valuation bases and should not be interpreted as directly comparable estimates.")
                        comparison = pd.DataFrame({"Valuation (₹ Cr)": [revenue_result["Equity Value"], vc_result["Pre-Money Valuation"]]}, index=["Revenue method · Equity value", "VC method · Pre-money"])
                        st.bar_chart(comparison, horizontal=True)
                        if vc_result["Initial Ownership (%)"] > 50:
                            st.warning(f"The VC method implies an investor would need approximately {vc_result['Initial Ownership (%)']:.2f}% initial ownership under these assumptions. This is a substantial ownership requirement and should prompt a review of the exit value, investment size and target return assumptions.")
                    elif revenue_result:
                        st.write(f"The Revenue Multiple method estimates equity value at ₹{revenue_result['Equity Value']:,.2f} Cr using the supplied {revenue_result['EV/Revenue Multiple']:,.2f}x revenue multiple.")
                    elif vc_result:
                        st.write(f"The VC method implies a pre-money valuation of ₹{vc_result['Pre-Money Valuation']:,.2f} Cr under the supplied investment and exit assumptions.")

                    st.subheader("AI-identified information gaps")
                    missing = assessment.get("missing_information", [])
                    if missing:
                        for item in missing:
                            st.write(f"• {item}")
                    else:
                        st.write("The AI did not identify additional information gaps.")

                    st.subheader("Key assumptions used")
                    assumptions = {
                        "Revenue (₹ Cr)": revenue, "EV/Revenue multiple (x)": revenue_multiple,
                        "Debt (₹ Cr)": debt, "Cash (₹ Cr)": cash,
                        "Investment amount (₹ Cr)": investment_amount,
                        "Assumed exit equity value (₹ Cr)": exit_equity_value,
                        "Exit horizon (years)": investment_years,
                        "Required IRR (%)": required_irr, "Future dilution (%)": dilution
                    }
                    st.dataframe(pd.DataFrame({"Assumption": list(assumptions.keys()), "Input": list(assumptions.values())}), hide_index=True, use_container_width=True)

                    all_warnings = report.get("Warnings", [])
                    if all_warnings:
                        st.subheader("Engine warnings")
                        for warning in all_warnings:
                            st.warning(warning)

                    st.download_button("Download valuation report (JSON)", data=json.dumps({"AI assessment": assessment, "Validation": validation, "Financial report": report, "Assumptions": assumptions}, indent=2), file_name=f"{startup_name.strip().replace(' ', '_')}_valuation_report.json", mime="application/json")
                    with st.expander("View complete technical output (JSON)"):
                        st.json(report)

        except Exception as error:
            st.error(f"Analysis could not be completed: {error}")

with st.expander("About StartupVal"):
    st.write("StartupVal combines AI-assisted startup assessment with deterministic financial calculations. The AI layer classifies the business and recommends methods; the Python valuation engine performs the calculations using the inputs supplied by the user.")
    st.markdown("**Current prototype limitations**")
    st.write("• Comparable-company multiples must be supplied by the user; they are not automatically researched or verified.\n• AI-identified metrics such as ARR, CAC, LTV and churn are informational prompts and are not currently inputs to the valuation formulas.\n• Valuations are indicative and sensitive to assumptions.")

streamlit run app.py
