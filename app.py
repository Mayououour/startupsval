import streamlit as st
from google import genai
from ai_engine import assess_startup_with_ai
from valuation_engine import integrated_valuation
from validation import validate_valuation_request

st.set_page_config(page_title="StartupVal", page_icon="📊", layout="wide")
st.title("StartupVal")
st.caption("AI-powered startup valuation decision-support platform")
st.info("Indicative valuation estimates only; not investment recommendations.")

with st.sidebar:
    st.header("Startup profile")
    startup_name = st.text_input("Startup name", "My Startup")
    industry = st.selectbox("Industry", ["B2B SaaS", "Fintech", "Healthcare", "Consumer Technology", "E-commerce", "Manufacturing", "Clean Technology", "Other"])
    stage = st.selectbox("Startup stage", ["pre-revenue", "early-revenue", "growth"])
    description = st.text_area("Describe the startup", height=180)

st.header("Financial inputs (₹ crore)")
c1, c2, c3 = st.columns(3)
with c1:
    revenue = st.number_input("Annual revenue", min_value=0.0, value=0.0)
    debt = st.number_input("Total debt", min_value=0.0, value=0.0)
with c2:
    cash = st.number_input("Cash and equivalents", min_value=0.0, value=0.0)
    investment_amount = st.number_input("Proposed investment", min_value=0.0, value=0.0)
with c3:
    exit_equity_value = st.number_input("Assumed exit equity value", min_value=0.0, value=0.0)
    investment_years = st.number_input("Exit horizon (years)", min_value=1, value=5)

required_irr = st.number_input("Investor required IRR (%)", min_value=0.0, value=35.0)
dilution = st.number_input("Expected future dilution (%)", min_value=0.0, max_value=99.0, value=20.0)
revenue_multiple = st.number_input("EV/Revenue multiple (x), if sourced", min_value=0.0, value=0.0)

if st.button("Analyse startup", type="primary", use_container_width=True):
    if not description.strip():
        st.error("Please describe the startup.")
    elif not st.secrets.get("GEMINI_API_KEY"):
        st.error("Gemini API key is not configured in Streamlit Secrets.")
    else:
        try:
            client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
            with st.spinner("Analysing startup and validating inputs..."):
                assessment = assess_startup_with_ai(description, client)
                st.subheader("AI assessment")
                st.json(assessment)
                if str(assessment.get("stage", "")).strip().lower() != stage:
                    st.warning("AI stage differs from your selected stage. Review the classification before valuation.")
                else:
                    data = {
                        "company_name": startup_name, "stage": stage,
                        "revenue": revenue, "revenue_multiple": revenue_multiple,
                        "debt": debt, "cash": cash,
                        "investment_amount": investment_amount,
                        "exit_equity_value": exit_equity_value,
                        "investment_years": investment_years,
                        "required_irr": required_irr, "dilution": dilution
                    }
                    validation_result = validate_valuation_request(
                        data, assessment.get("recommended_methods", [])
                    )
                    if not validation_result["valid"]:
                        st.warning("Some recommended methods did not pass validation.")
                        for error in validation_result["errors"]:
                            st.write("•", error)
                        for warning in validation_result["warnings"]:
                            st.write("•", warning)
                    else:
                        report = integrated_valuation(
                            validation_result["data"],
                            methods=validation_result["methods"]
                        )
                        st.success("Analysis completed.")
                        st.subheader("Validation")
                        st.json({"methods": validation_result["methods"], "warnings": validation_result["warnings"]})
                        st.subheader("Financial valuation results")
                        st.json(report)
                        st.caption("Different methods may estimate different valuation concepts. Interpret outputs in context.")
        except Exception as error:
            st.error(f"Analysis could not be completed: {error}")

with st.expander("About StartupVal"):
    st.write("StartupVal combines AI-assisted startup assessment with deterministic financial calculations. AI does not create financial inputs or override the valuation engine.")
