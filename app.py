import json
import streamlit as st
import pandas as pd
from pathlib import Path
from google import genai
from ai_engine import assess_startup_with_ai
from valuation_engine import integrated_valuation
from validation import validate_valuation_request
from valuation_insights import build_valuation_insights, generate_ai_interpretation
from comparable_research import (discover_peer_candidates, blank_peer, sector_framework, evaluate_peer_records, apply_peer_multiple, PEER_FIELDS)
from scenario_engine import calculate_operating_scenario, calculate_dcf_sensitivity
from pdf_report import build_valuation_pdf

st.set_page_config(
    page_title="startupsVAL | Startup Intelligence & Valuation",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------ DESIGN SYSTEM ------------------------------
st.markdown("""
<style>
:root {
  --sv-bg:#080D19; --sv-panel:#101827; --sv-panel2:#142238;
  --sv-border:rgba(151,177,205,.17); --sv-muted:#9AAAC0;
  --sv-text:#F2F6FC; --sv-cyan:#00C9DC; --sv-gold:#FFD04A;
}
.stApp {background:radial-gradient(ellipse at 82% 0%,#10243A 0%,#080D19 48%);color:var(--sv-text)}
.block-container {max-width:1450px;padding-top:1.8rem;padding-bottom:2.5rem}
[data-testid="stSidebar"] {background:#0B1423;border-right:1px solid var(--sv-border)}
[data-testid="stSidebar"] .block-container {padding-top:1rem}
h1,h2,h3 {letter-spacing:-.035em;color:#F5F8FD}
h1 {font-weight:800!important}
p,label,.stMarkdown {color:#D8E2EF}
[data-testid="stMetric"] {background:linear-gradient(145deg,#14243A,#101827);border:1px solid var(--sv-border);border-radius:17px;padding:17px;min-height:112px}
[data-testid="stMetricLabel"] {color:#A9B8CC!important}
[data-testid="stMetricValue"] {color:#F5F8FD!important;font-weight:800}
div[data-testid="stForm"] {background:rgba(16,24,39,.72);border:1px solid var(--sv-border);border-radius:17px;padding:1rem}
.stButton>button,[data-testid="stFormSubmitButton"]>button {
  border:1px solid rgba(86,205,220,.32)!important;border-radius:12px!important;
  min-height:2.75rem;font-weight:700;
  background:#14263B!important;color:#E8F3FC!important;
  transition:background .18s ease,border-color .18s ease,transform .18s ease;
}
.stButton>button:hover,[data-testid="stFormSubmitButton"]>button:hover {
  border-color:#36C7D7!important;background:#1B3850!important;
  color:#FFFFFF!important;transform:translateY(-1px);
}
.stButton>button[kind="primary"],[data-testid="stFormSubmitButton"]>button {
  background:#08AFC0!important;border-color:#08AFC0!important;color:#06131F!important;
}
.stButton>button[kind="primary"]:hover,[data-testid="stFormSubmitButton"]>button:hover {
  background:#22C4D2!important;border-color:#22C4D2!important;color:#06131F!important;
}
div[data-testid="stExpander"] {border:1px solid var(--sv-border);border-radius:14px;background:rgba(16,24,39,.6)}
div[data-testid="stTabs"] button {font-weight:700}
/* Clickable top navigation */
.sv-nav-caption {color:#8FA4BD;font-size:.68rem;text-transform:uppercase;letter-spacing:.14em;font-weight:800;margin:0 0 .35rem .1rem}
div[data-testid="stElementContainer"]:has(button[kind="secondary"]) button {
  border-radius:12px!important; min-height:2.75rem!important;
}
div[data-testid="stElementContainer"]:has(button[kind="secondary"]) button:hover {
  border-color:var(--sv-cyan)!important; color:#72E9F2!important;
}
/* Give the brand mark breathing room; never crop or distort it. */
div[data-testid="stImage"] {padding-top:.35rem;padding-bottom:.35rem}
[data-testid="stSidebarCollapseButton"] button,
button[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarExpandButton"] button,
button[data-testid="stSidebarExpandButton"] {
  border:1px solid rgba(0,201,220,.4)!important;border-radius:10px!important;
  min-width:6.4rem!important;min-height:2.2rem!important;
  background:#11243A!important;color:#DCEAF7!important;
}
[data-testid="stSidebarCollapseButton"] svg,
button[data-testid="stSidebarCollapseButton"] svg,
[data-testid="stSidebarExpandButton"] svg,
button[data-testid="stSidebarExpandButton"] svg {display:none!important}
[data-testid="stSidebarCollapseButton"] button::after,
button[data-testid="stSidebarCollapseButton"]::after {content:"Hide inputs";font-size:.72rem;font-weight:750}
[data-testid="stSidebarExpandButton"] button::after,
button[data-testid="stSidebarExpandButton"]::after {content:"Open inputs";font-size:.72rem;font-weight:750}
.sv-topbar {display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:.35rem 0 .75rem;border-bottom:1px solid var(--sv-border);margin-bottom:1.2rem}
.sv-brand {font-size:1.35rem;font-weight:900;letter-spacing:-.06em;color:#F5F8FD}
.sv-brand span {color:var(--sv-gold)}
.sv-eyebrow {color:var(--sv-cyan);text-transform:uppercase;letter-spacing:.16em;font-size:.72rem;font-weight:850}
.sv-hero {padding:2rem 2.1rem;border:1px solid var(--sv-border);border-radius:23px;background:linear-gradient(115deg,rgba(17,36,57,.98),rgba(11,20,35,.98));margin:.8rem 0 1.2rem;position:relative;overflow:hidden}
.sv-hero h1 {font-size:clamp(2.2rem,5vw,4.3rem);line-height:1.02;margin:.5rem 0 .8rem}
.sv-subtitle {color:#B7C6D9;font-size:1.08rem;max-width:760px;line-height:1.65}
.sv-pill {display:inline-block;padding:.32rem .72rem;border-radius:999px;border:1px solid rgba(0,201,220,.3);background:rgba(0,201,220,.08);color:#72E9F2;font-size:.75rem;font-weight:750}
.sv-card {background:linear-gradient(145deg,rgba(20,34,56,.98),rgba(13,23,39,.98));border:1px solid var(--sv-border);border-radius:17px;padding:1.15rem 1.2rem;height:100%}
.sv-card-label {color:#A8B7CB;font-size:.8rem;margin-bottom:.4rem}
.sv-card-value {color:#F4F7FC;font-size:1.48rem;font-weight:850;letter-spacing:-.035em}
.sv-card-foot {color:#A8B7CB;font-size:.8rem;margin-top:.4rem;line-height:1.45}
.sv-feature {background:rgba(17,29,47,.86);border:1px solid var(--sv-border);border-radius:18px;padding:1.25rem;height:100%;min-height:175px}
.sv-feature-icon {font-size:1.55rem;margin-bottom:.65rem}
.sv-feature-title {font-size:1.05rem;font-weight:800;color:#F4F7FC;margin-bottom:.35rem}
.sv-feature-copy {font-size:.87rem;line-height:1.55;color:#AEBED2}
.sv-footer {margin-top:3rem;padding:1.7rem 0 .7rem;border-top:1px solid var(--sv-border);color:#A9B8CC}
.sv-footer-title {font-weight:900;font-size:1.2rem;letter-spacing:-.04em;color:#F4F7FC}
.sv-footer-title span {color:var(--sv-gold)}
.sv-muted {color:var(--sv-muted)}
hr {border-color:var(--sv-border)}
</style>
""", unsafe_allow_html=True)

# ------------------------------ HELPERS ------------------------------------
def money(value):
    return f"₹{float(value):,.2f} Cr"

def render_kpi(label, value, foot=""):
    st.markdown(
        f'<div class="sv-card"><div class="sv-card-label">{label}</div>'
        f'<div class="sv-card-value">{value}</div>'
        f'<div class="sv-card-foot">{foot}</div></div>',
        unsafe_allow_html=True,
    )

# ------------------------------ WEBSITE NAVIGATION --------------------------
def set_page(destination):
    st.session_state["main_navigation"] = destination

st.session_state.setdefault("main_navigation", "Home")
nav_col1, nav_col2 = st.columns([1.05, 5.2], vertical_alignment="center")
with nav_col1:
    if Path("startupsVAL_logo_padded.png").exists():
        st.image("startupsVAL_logo_padded.png", width=155)
    elif Path("startupsVAL_logo.png").exists():
        st.image("startupsVAL_logo.png", width=145)
    else:
        st.markdown('<div class="sv-brand">startups<span>VAL</span></div>', unsafe_allow_html=True)

with nav_col2:
    st.markdown('<div class="sv-nav-caption">Explore startupsVAL</div>', unsafe_allow_html=True)
    nav_items = [
        ("Home", "⌂", "Home"),
        ("Analyse a startup", "↗", "Analyse"),
        ("Startup directory", "▦", "Directory"),
        ("Market intelligence", "⌕", "Market intel"),
        ("About", "ⓘ", "About"),
    ]
    nav_cols = st.columns([0.82, 1.42, 1.35, 1.48, 0.82], gap="small")
    for col, (destination, icon, short_label) in zip(nav_cols, nav_items):
        with col:
            active = st.session_state["main_navigation"] == destination
            label = f"{icon}  {short_label}  ›"
            st.button(
                label,
                key=f"nav_{short_label.lower().replace(' ', '_')}",
                type="primary" if active else "secondary",
                use_container_width=True,
                on_click=set_page,
                args=(destination,),
            )
page = st.session_state["main_navigation"]

# ------------------------------ ANALYSIS INPUTS -----------------------------
if page == "Analyse a startup":
    with st.sidebar:
        st.markdown("## 📝 Startup inputs")
        st.caption("Complete the profile and financial assumptions below, then select Run valuation analysis.")
        st.markdown("---")
        with st.form("startup_profile_form"):
            startup_name = st.text_input("Startup name", "FlowTech")
            industry = st.selectbox(
                "Industry", ["B2B SaaS", "Fintech", "Healthcare", "Consumer Technology",
                "E-commerce", "Manufacturing", "Clean Technology", "Other"]
            )
            stage = st.selectbox("Startup stage", ["pre-revenue", "early-revenue", "growth"], index=1)
            description = st.text_area(
                "Business description",
                "FlowTech is a B2B SaaS startup providing workflow automation solutions to small and medium-sized businesses in India. It generates recurring subscription revenue and is looking to raise funds to expand its customer base.",
                height=145
            )
            st.markdown("---")
            st.markdown("### Financial assumptions")
            st.caption("All monetary values are in Rs crore.")
            revenue = st.number_input("Annual revenue", min_value=0.0, value=10.0, step=0.5)
            revenue_multiple = st.number_input("EV / Revenue multiple (x)", min_value=0.0, value=5.0, step=0.5)
            debt = st.number_input("Total debt", min_value=0.0, value=1.0, step=0.5)
            cash = st.number_input("Cash and equivalents", min_value=0.0, value=2.0, step=0.5)
            investment_amount = st.number_input("Proposed investment", min_value=0.0, value=5.0, step=0.5)
            exit_equity_value = st.number_input("Assumed exit equity value", min_value=0.0, value=50.0, step=1.0)
            investment_years = st.number_input("Exit horizon (years)", min_value=1, value=5, step=1)
            required_irr = st.number_input("Investor required IRR (%)", min_value=0.0, value=35.0, step=1.0)
            dilution = st.number_input("Future dilution (%)", min_value=0.0, max_value=99.0, value=20.0, step=1.0)
            analyse = st.form_submit_button("Run valuation analysis", use_container_width=True)
        st.caption("Indicative decision support · Not investment advice")
else:
    analyse = False

# ------------------------------ HOME & INFORMATION PAGES -------------------
if page == "Analyse a startup":
    st.markdown("""
    <div class="sv-hero" style="padding:1.35rem 1.6rem">
      <div class="sv-eyebrow">Getting started · 5 simple steps</div>
      <h1 style="font-size:2rem;margin:.45rem 0">Let's understand your startup.</h1>
      <div class="sv-subtitle" style="font-size:.96rem">
        Use the <b>Startup inputs</b> panel on the left. Complete the company profile and financial assumptions,
        then click <b>Run valuation analysis</b> at the bottom of the panel.
      </div>
    </div>
    """, unsafe_allow_html=True)
    guide = st.columns(5)
    guide_items = [
        ("01", "Profile", "Enter the name, industry and business description."),
        ("02", "Stage", "Choose the current startup stage."),
        ("03", "Financials", "Enter revenue, debt, cash and investment assumptions."),
        ("04", "Analyse", "Click Run valuation analysis."),
        ("05", "Review", "Explore valuation outputs, insights and your report."),
    ]
    for col, (number, title, copy) in zip(guide, guide_items):
        with col:
            st.markdown(
                f'<div class="sv-card"><div class="sv-eyebrow">{number}</div>'
                f'<div class="sv-feature-title">{title}</div>'
                f'<div class="sv-feature-copy">{copy}</div></div>',
                unsafe_allow_html=True,
            )
    st.info("Your inputs are in the left-hand **Startup inputs** panel. If it is hidden, use the sidebar control at the top-left to open it.")

if page == "Home":
    st.markdown("""
    <div class="sv-hero">
      <div class="sv-eyebrow">Startup intelligence · Financial analytics</div>
      <h1>See beyond the pitch.<br><span style="color:#00C9DC">Understand the value.</span></h1>
      <div class="sv-subtitle">A structured platform to assess startups, explore valuation scenarios and interpret the financial assumptions behind a company's potential.</div>
      <div style="display:flex;gap:.55rem;flex-wrap:wrap;margin-top:1.15rem">
        <span class="sv-pill">AI-assisted assessment</span><span class="sv-pill">Financial valuation</span><span class="sv-pill">Analytical insights</span>
      </div>
    </div>
    """, unsafe_allow_html=True)
    cta1, cta2 = st.columns([1, 3])
    with cta1:
        st.button("Start analysing →", use_container_width=True, on_click=set_page, args=("Analyse a startup",))
    with cta2:
        st.markdown("<div style='padding:.55rem 0;color:#AEBED2'>Explore the tools and intelligence modules available in the platform.</div>", unsafe_allow_html=True)
    st.markdown("### Explore the platform")
    feature_cols = st.columns(3)
    features = [
        ("🧮", "Startup valuation", "Estimate value using Revenue Multiples, Scorecard, VC Method and DCF where inputs support them."),
        ("🧠", "AI business assessment", "Interpret business models, classify startup stages and identify information gaps for further diligence."),
        ("📊", "Financial intelligence", "Understand assumptions, ownership requirements, valuation drivers and method-wise outputs."),
        ("🏢", "Startup directory", "A future searchable directory of startup profiles, business models and financial snapshots."),
        ("🔎", "Market intelligence", "A future research space for industry benchmarks, comparable companies and market context."),
        ("📄", "Reports & insights", "A future report centre for structured valuation outputs and decision-ready summaries."),
    ]
    for i,(icon,title,copy) in enumerate(features):
        with feature_cols[i%3]:
            st.markdown(f'<div class="sv-feature"><div class="sv-feature-icon">{icon}</div><div class="sv-feature-title">{title}</div><div class="sv-feature-copy">{copy}</div></div>', unsafe_allow_html=True)
        if i%3==2 and i<5:
            feature_cols=st.columns(3)
    st.markdown("### How startupsVAL works")
    flow=st.columns(4)
    for col,num,title,copy in zip(flow,["01","02","03","04"],["Assess","Validate","Value","Interpret"],["Understand the business","Check inputs and assumptions","Run relevant methods","Explain outputs and gaps"]):
        with col:
            st.markdown(f'<div class="sv-card"><div class="sv-eyebrow">{num}</div><div class="sv-feature-title">{title}</div><div class="sv-feature-copy">{copy}</div></div>',unsafe_allow_html=True)

elif page == "Startup directory":
    st.markdown('<div class="sv-eyebrow">Discover</div><h1>Startup directory</h1>',unsafe_allow_html=True)
    st.info("The startup directory is planned for a future release. It will host searchable startup profiles and structured company information.")
    st.markdown("**Planned capabilities**")
    st.write("• Browse startups by sector and stage\n• View business model and funding snapshots\n• Compare selected startups\n• Open a profile for valuation analysis")

elif page == "Market intelligence":
    st.markdown('<div class="sv-eyebrow">Research & benchmarks</div><h1>Comparable company research</h1>', unsafe_allow_html=True)
    st.markdown("Build a transparent peer set, capture source evidence and calculate a benchmark from verified inputs. AI suggests candidate names only; it does not supply financial figures or verify sources.")

    with st.expander("How this research workflow works", expanded=True):
        st.markdown("""1. **Discover candidates:** Gemini proposes possible peers based on the business model.
2. **Research and record:** enter enterprise value, revenue, reporting period and source details from public disclosures.
3. **Screen and benchmark:** startupsVAL scores comparability and calculates multiples only for verified, source-backed records.
4. **Apply benchmark:** use the peer median or quartiles in an illustrative revenue-multiple calculation.""")
        st.caption("No paid search or data API is used. Candidate suggestions are not live research. Financial data must be independently checked against filings, annual reports, investor relations pages or credible transaction disclosures.")

    st.markdown("### 1 · Define the target startup")
    with st.form("peer_discovery_form"):
        d1, d2 = st.columns(2)
        with d1:
            target_name = st.text_input("Startup name", "FlowTech", key="peer_target_name")
            target_industry = st.text_input("Industry / sub-sector", "B2B SaaS workflow automation", key="peer_target_industry")
            target_model = st.text_input("Business model", "B2B subscription software", key="peer_target_model")
        with d2:
            target_geo = st.text_input("Primary geography", "India", key="peer_target_geo")
            target_desc = st.text_area("What does the startup do?", "Workflow automation software for small and medium-sized businesses, earning recurring subscription revenue.", height=105, key="peer_target_desc")
            candidate_count = st.slider("Candidate suggestions (maximum 3)", 1, 3, 3)
        discover = st.form_submit_button("Discover comparable candidates", use_container_width=True)

    framework = sector_framework(target_industry)
    st.markdown("**Sector-specific comparability checks**")
    st.write(" · ".join(framework))

    if discover:
        if not target_name.strip() or not target_industry.strip() or not target_desc.strip():
            st.error("Enter the startup name, industry and description first.")
        elif not st.secrets.get("GEMINI_API_KEY"):
            st.error("Gemini API key is not configured in Streamlit Secrets.")
        else:
            try:
                peer_cache_key = "|".join([target_name.strip(), target_industry.strip(),
                                           target_model.strip(), target_geo.strip(), target_desc.strip(),
                                           str(candidate_count)])
                peer_cache = st.session_state.setdefault("peer_candidate_cache", {})
                found = peer_cache.get(peer_cache_key)
                if found is None:
                    with st.spinner("Generating up to three candidate names (no financial data is generated)..."):
                        client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
                        found = discover_peer_candidates(client, target_name, target_industry, target_model, target_geo, target_desc, candidate_count)
                    peer_cache[peer_cache_key] = found
                st.session_state["peer_candidates"] = found
                st.session_state["peer_target_profile"] = {"startup_name": target_name, "industry": target_industry, "business_model": target_model, "geography": target_geo, "description": target_desc}
                st.session_state["peer_research_rows"] = [blank_peer(c.get("company", ""), c.get("business_model", ""), c.get("geography", "")) for c in found]
                st.success(f"Generated {len(found)} candidate suggestions. These are unverified until researched.")
            except Exception as err:
                st.warning(
                    "Sorry, the data-centre coffee machine is apparently very popular today. "
                    "Gemini could not complete candidate discovery. Your saved peer research and "
                    "all Python-based calculations remain available; please retry discovery later."
                )
                with st.expander("Candidate discovery technical details"):
                    st.caption(str(err))

    candidates = st.session_state.get("peer_candidates", [])
    if candidates:
        st.markdown("### 2 · Review candidate suggestions")
        st.dataframe(pd.DataFrame([{
            "Candidate": c.get("company", ""), "Candidate type": c.get("candidate_type", "Not specified"),
            "Business model": c.get("business_model", ""), "Geography": c.get("geography", ""),
            "Why it may be comparable": c.get("similarity_rationale", ""),
            "Differences to investigate": "; ".join(c.get("differences_to_check", []))
        } for c in candidates]), hide_index=True, use_container_width=True)
        st.warning("These names are AI-generated research leads, not confirmed comparable companies. Check that each entity exists, is active in the relevant business and has sufficiently similar economics.")

        st.markdown("### 3 · Enter source-backed peer data")
        st.caption("All monetary values are ₹ crore. Mark Verified only after checking the source and confirming that EV and revenue refer to compatible dates/periods. Include a direct source URL.")
        edited = st.data_editor(
            st.session_state.get("peer_research_rows", []),
            column_config={
                "Verified": st.column_config.CheckboxColumn("Verified", help="Tick only after independently checking the source and figures."),
                "Enterprise value (₹ Cr)": st.column_config.NumberColumn(format="%.2f", min_value=0.0),
                "Revenue (₹ Cr)": st.column_config.NumberColumn(format="%.2f", min_value=0.0),
                "Source URL": st.column_config.LinkColumn("Source URL", help="Direct link to the disclosure or source."),
            },
            num_rows="dynamic", use_container_width=True, hide_index=True, key="peer_research_editor"
        )
        # Streamlit returns the same data structure that was passed into data_editor.
        # Here the input is a list of dictionaries, so edited is normally a list,
        # not a pandas DataFrame. Keep compatibility with either return type.
        if isinstance(edited, pd.DataFrame):
            edited_records = edited.to_dict(orient="records")
        elif isinstance(edited, list):
            edited_records = edited
        else:
            edited_records = []

        st.session_state["peer_research_rows"] = edited_records

        if st.button("Evaluate peer set", type="primary", use_container_width=True):
            target = st.session_state.get("peer_target_profile", {})
            benchmark = evaluate_peer_records(target, st.session_state.get("peer_research_rows", edited_records))
            st.session_state["peer_benchmark"] = benchmark

    benchmark = st.session_state.get("peer_benchmark")
    if benchmark:
        st.markdown("### 4 · Comparability and benchmark results")
        st.caption(benchmark["method_note"])
        if benchmark["eligible_peers"]:
            b1, b2, b3, b4 = st.columns(4)
            b1.metric("Verified peers", benchmark["peer_count"])
            b2.metric("Median EV / Revenue", f"{benchmark['median']:.2f}x")
            b3.metric("Lower quartile", f"{benchmark['lower_quartile']:.2f}x")
            b4.metric("Upper quartile", f"{benchmark['upper_quartile']:.2f}x")
            st.dataframe(pd.DataFrame(benchmark["eligible_peers"]), hide_index=True, use_container_width=True)
        else:
            st.info("No records currently qualify for the benchmark. Add source-backed financials, complete the periods and mark the records verified.")
        if benchmark["scored_records"]:
            with st.expander("Peer comparability scorecard"):
                st.dataframe(pd.DataFrame(benchmark["scored_records"])[["Company", "Business model fit", "Geography fit", "Source verification", "Period alignment evidence", "Financial data completeness", "Comparability score"]], hide_index=True, use_container_width=True)
        if benchmark["excluded_peers"]:
            with st.expander("Excluded records and reasons"):
                st.dataframe(pd.DataFrame(benchmark["excluded_peers"]), hide_index=True, use_container_width=True)
        for warning in benchmark["warnings"]:
            st.warning(warning)

        st.markdown("### 5 · Apply a verified benchmark")
        if benchmark["peer_count"]:
            with st.form("apply_peer_benchmark_form"):
                v1, v2, v3 = st.columns(3)
                with v1:
                    target_revenue = st.number_input("Target startup annual revenue (₹ Cr)", min_value=0.01, value=10.0, step=0.5)
                    selected_peer_stat = st.selectbox("Peer benchmark", ["Median", "Lower quartile", "Upper quartile"])
                with v2:
                    target_debt = st.number_input("Debt (₹ Cr)", min_value=0.0, value=0.0, step=0.5)
                with v3:
                    target_cash = st.number_input("Cash (₹ Cr)", min_value=0.0, value=0.0, step=0.5)
                apply_peer = st.form_submit_button("Calculate indicative valuation", use_container_width=True)
            if apply_peer:
                try:
                    applied = apply_peer_multiple(target_revenue, benchmark, selected_peer_stat, target_debt, target_cash)
                    st.session_state["peer_applied_result"] = applied
                except Exception as err:
                    st.error(str(err))
            applied = st.session_state.get("peer_applied_result")
            if applied:
                r1, r2, r3 = st.columns(3)
                r1.metric("Selected EV / Revenue", f"{applied['EV/Revenue (x)']:.2f}x")
                r2.metric("Indicative enterprise value", money(applied["Enterprise value (₹ Cr)"]))
                r3.metric("Indicative equity value", money(applied["Equity value (₹ Cr)"]))
                st.caption("Illustrative output based on the entered target revenue and selected verified-peer statistic. It is not an independently determined fair value.")

        with st.expander("Research methodology and limitations"):
            st.write("• Comparability score is a transparent heuristic: business-model fit (35), geography fit (20), source verification (20), period evidence (10) and financial completeness (15).")
            st.write("• A score is a screening aid, not a probability or proof that two companies are comparable.")
            st.write("• The current benchmark is EV/Revenue only. Other multiples require additional sector-appropriate financial data and should not be inferred from this dataset.")
            st.write("• Do not use funding-round equity valuations as enterprise value without a defensible bridge. Avoid mixing GMV with revenue, or mismatched financial periods.")
            st.write("• Candidate discovery is AI-assisted and uses model knowledge; there is no live web search, automated scraping or external financial database connection in this no-cost version.")

elif page == "About":
    st.markdown('<div class="sv-eyebrow">About the product</div><h1>Built for clearer startup decisions.</h1>',unsafe_allow_html=True)
    st.write("startupsVAL combines AI-assisted business assessment with deterministic financial calculations. AI interprets the startup profile and recommends methods; the Python engine calculates valuation outputs using supplied assumptions.")
    st.markdown("**Current methods**")
    st.write("Revenue Multiple · Scorecard · VC Method · DCF / FCFF · DCF sensitivity analysis · Comparable multiple calculations")
    st.caption("Prototype limitations: peer data is user-supplied and not automatically researched; AI-identified operating metrics are diligence prompts unless explicitly included in the financial model.")

# ------------------------------ ANALYSIS -----------------------------------
if analyse:
    if not startup_name.strip():
        st.error("Please enter a startup name.")
    elif not description.strip():
        st.error("Please describe the startup.")
    else:
        try:
            # Reuse a successful assessment for identical descriptions within this session.
            client = None
            cache_key = f"{industry}|{stage}|{description.strip()}"
            cached_assessments = st.session_state.setdefault("startup_assessment_cache", {})
            assessment = cached_assessments.get(cache_key)
            ai_unavailable_reason = None
            if st.secrets.get("GEMINI_API_KEY"):
                try:
                    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
                except Exception as client_error:
                    ai_unavailable_reason = str(client_error)

            if assessment is None and client is not None:
                try:
                    with st.spinner("Checking the business profile with the AI analyst..."):
                        assessment = assess_startup_with_ai(description, client)
                    cached_assessments[cache_key] = assessment
                except Exception as ai_error:
                    ai_unavailable_reason = str(ai_error)
            elif assessment is None:
                ai_unavailable_reason = "Gemini API key is not configured."

            if assessment is None:
                # Deterministic fallback: use the user's selected industry and stage.
                methods_by_stage = {
                    "pre-revenue": ["scorecard"],
                    "early-revenue": ["revenue", "vc"],
                    "growth": ["revenue", "dcf", "vc"],
                }
                assessment = {
                    "industry": industry,
                    "business_model": "Not AI-assessed — please confirm from your business description.",
                    "stage": stage,
                    "recommended_methods": methods_by_stage.get(stage, ["revenue"]),
                    "reasoning": (
                        "A provisional assessment has been created from your selected industry "
                        "and startup stage. Review the recommended methods and assumptions before "
                        "relying on the results."
                    ),
                    "missing_information": [
                        "Confirm the business model and revenue quality.",
                        "Provide source-backed comparable-company evidence where available.",
                        "Validate forecasts, margins, cash flows and funding assumptions.",
                    ],
                    "confidence": "Not AI-assessed",
                }
                st.warning(
                    "Sorry, looks like someone at the data centre has stepped out for a coffee. "
                    "Gemini is temporarily unavailable, so we've switched to manual mode. "
                    "Your Python valuation calculations can still run using your selected industry, "
                    "stage and financial inputs. AI-generated insights and peer suggestions may be unavailable."
                )
                if ai_unavailable_reason:
                    with st.expander("Technical details (optional)"):
                        st.caption(ai_unavailable_reason)

            st.markdown("## Startup assessment")
            a1, a2, a3 = st.columns(3)
            a1.metric("Industry identified", assessment.get("industry", industry))
            a2.metric("Business model", assessment.get("business_model", "Not identified"))
            a3.metric("AI-assessed stage", assessment.get("stage", "Not identified"))
            st.markdown("**AI rationale**")
            st.write(assessment.get("reasoning", "No explanation was returned."))
            st.caption(f"AI confidence: {assessment.get('confidence', 'Not provided')}")

            ai_stage = str(assessment.get("stage", "")).strip().lower()
            if ai_stage != stage:
                st.warning(
                    f"AI stage suggestion (**{ai_stage or 'unknown'}**) differs from your selected stage (**{stage}**). "
                    "The selected stage will control method eligibility; please review this assumption."
                )
                assessment["stage"] = stage
                ai_stage = stage
            if ai_stage == stage:
                data = {
                    "company_name": startup_name.strip(), "stage": stage,
                    "revenue": revenue, "revenue_multiple": revenue_multiple,
                    "debt": debt, "cash": cash,
                    "investment_amount": investment_amount,
                    "exit_equity_value": exit_equity_value,
                    "investment_years": investment_years,
                    "required_irr": required_irr, "dilution": dilution,
                }
                validation = validate_valuation_request(data, assessment.get("recommended_methods", []))
                st.markdown("---")
                st.markdown("## Validation")
                if validation.get("valid"):
                    st.success("Required inputs passed validation.")
                else:
                    st.error("Some required inputs need attention before valuation can proceed.")
                    for item in validation.get("errors", []):
                        st.write(f"• {item}")
                for warning in validation.get("warnings", []):
                    st.warning(warning)

                if validation.get("valid"):
                    report = integrated_valuation(validation["data"], methods=validation["methods"])
                    results = report.get("Valuation Results", {})
                    revenue_result = results.get("Revenue Multiples")
                    vc_result = results.get("VC Method")
                    dcf_result = results.get("DCF")
                    score_result = results.get("Scorecard")

                    st.markdown("---")
                    st.markdown("## Valuation dashboard")
                    st.caption(f"{report.get('Company', startup_name)}  ·  {report.get('Stage', stage)}  ·  INR crore")

                    # Keep distinct valuation bases separate.
                    kpis = st.columns(3)
                    if revenue_result:
                        with kpis[0]:
                            render_kpi("Revenue method · Equity value", money(revenue_result["Equity Value"]),
                                       f"Enterprise value: {money(revenue_result['Enterprise Value'])}")
                    if vc_result:
                        with kpis[1]:
                            render_kpi("VC method · Pre-money valuation", money(vc_result["Pre-Money Valuation"]),
                                       f"Post-money: {money(vc_result['Post-Money Valuation'])}")
                    if dcf_result:
                        with kpis[2]:
                            render_kpi("DCF · Equity value", money(dcf_result.get("Equity Value", 0)),
                                       "Based on forecast FCFF and terminal value")
                    if score_result:
                        st.metric("Scorecard · Adjusted pre-money valuation",
                                  money(score_result["Adjusted Pre-Money Valuation"]))

                    scenario_rows_for_report = []
                    overview_tab, breakdown_tab, insights_tab, assumptions_tab, scenario_tab = st.tabs(
                        ["Overview", "Method breakdown", "AI insights", "Assumptions & data gaps", "Scenario analysis"]
                    )

                    with overview_tab:
                        st.subheader("Valuation outputs")
                        overview_rows = []
                        if revenue_result:
                            overview_rows.append({
                                "Method": "Revenue Multiple",
                                "Output type": "Equity value",
                                "Estimate (₹ Cr)": revenue_result["Equity Value"],
                                "Key driver": f"{revenue_result['EV/Revenue Multiple']:.2f}x EV / Revenue",
                            })
                        if vc_result:
                            overview_rows.append({
                                "Method": "VC Method",
                                "Output type": "Pre-money valuation",
                                "Estimate (₹ Cr)": vc_result["Pre-Money Valuation"],
                                "Key driver": f"{vc_result['Required IRR (%)']:.1f}% target IRR",
                            })
                        if dcf_result:
                            overview_rows.append({
                                "Method": "DCF",
                                "Output type": "Equity value",
                                "Estimate (₹ Cr)": dcf_result.get("Equity Value", 0),
                                "Key driver": "Forecast FCFF and terminal value",
                            })
                        if score_result:
                            overview_rows.append({
                                "Method": "Scorecard",
                                "Output type": "Pre-money valuation",
                                "Estimate (₹ Cr)": score_result["Adjusted Pre-Money Valuation"],
                                "Key driver": "Weighted qualitative factors",
                            })
                        if overview_rows:
                            st.dataframe(pd.DataFrame(overview_rows), hide_index=True, use_container_width=True)
                        if revenue_result and vc_result:
                            st.warning(
                                "Do not interpret these as a single valuation range. Revenue Multiple reports equity value, "
                                "whereas the VC Method reports pre-money valuation. They are different valuation bases."
                            )
                            st.markdown("**Method indications (retain each method basis)**")
                            chart_df = pd.DataFrame({
                                "Valuation (₹ Cr)": [
                                    revenue_result["Equity Value"],
                                    vc_result["Pre-Money Valuation"],
                                ]
                            }, index=["Revenue · Equity value", "VC · Pre-money"])
                            st.bar_chart(chart_df, horizontal=True)
                            st.caption("The bars show method outputs for scale only. Revenue is equity value; VC is pre-money valuation. Do not treat this chart as a direct like-for-like comparison or a confidence range.")
                            if vc_result["Initial Ownership (%)"] > 50:
                                st.warning(
                                    f"The VC method implies {vc_result['Initial Ownership (%)']:.1f}% initial investor ownership. "
                                    "This is a high ownership requirement; review the investment, exit and return assumptions."
                                )

                    with breakdown_tab:
                        if revenue_result:
                            with st.expander("Revenue Multiple Method", expanded=True):
                                x1, x2, x3 = st.columns(3)
                                x1.metric("Revenue", money(revenue_result["Revenue"]))
                                x2.metric("EV / Revenue", f"{revenue_result['EV/Revenue Multiple']:.2f}x")
                                x3.metric("Enterprise value", money(revenue_result["Enterprise Value"]))
                                st.dataframe(pd.DataFrame({
                                    "Equity value bridge": ["Enterprise value", "Less: debt", "Add: cash", "Equity value"],
                                    "Amount (₹ Cr)": [
                                        revenue_result["Enterprise Value"], -revenue_result["Debt"],
                                        revenue_result["Cash"], revenue_result["Equity Value"],
                                    ],
                                }), hide_index=True, use_container_width=True)
                                st.caption("EV = Revenue × EV/Revenue multiple. Equity value = EV − debt + cash.")
                        if vc_result:
                            with st.expander("Venture Capital (VC) Method", expanded=True):
                                x1, x2, x3 = st.columns(3)
                                x1.metric("Required exit proceeds", money(vc_result["Required Exit Proceeds"]))
                                x2.metric("Initial ownership", f"{vc_result['Initial Ownership (%)']:.2f}%")
                                x3.metric("Final ownership", f"{vc_result['Final Ownership (%)']:.2f}%")
                                vc_table = {
                                    "Output": ["Exit equity value", "Investment amount", "Target IRR",
                                               "Investment period", "Future dilution", "Required exit proceeds",
                                               "Initial ownership", "Final ownership", "Post-money valuation",
                                               "Pre-money valuation", "Actual expected IRR"],
                                    "Value": [
                                        money(vc_result["Exit Equity Value"]), money(vc_result["Investment Amount"]),
                                        f"{vc_result['Required IRR (%)']:.2f}%", f"{vc_result['Investment Period']} years",
                                        f"{vc_result['Future Dilution (%)']:.2f}%", money(vc_result["Required Exit Proceeds"]),
                                        f"{vc_result['Initial Ownership (%)']:.2f}%", f"{vc_result['Final Ownership (%)']:.2f}%",
                                        money(vc_result["Post-Money Valuation"]), money(vc_result["Pre-Money Valuation"]),
                                        f"{vc_result['Actual Expected IRR (%)']:.2f}%",
                                    ],
                                }
                                st.dataframe(pd.DataFrame(vc_table), hide_index=True, use_container_width=True)
                                st.caption("The VC method backs into the ownership and entry valuation needed to meet the investor's target return under the assumed exit scenario.")
                        if dcf_result:
                            with st.expander("Discounted Cash Flow (DCF)"):
                                st.json(dcf_result)
                        if score_result:
                            with st.expander("Scorecard Method"):
                                st.json(score_result)

                    with insights_tab:
                        st.subheader("Valuation intelligence")
                        st.caption("Rule-based diagnostics are calculated from the Python valuation outputs. AI commentary explains these results but does not change them.")
                        insights = build_valuation_insights(report, assessment)

                        comparison = insights.get("comparison")
                        if comparison:
                            ic1, ic2, ic3 = st.columns(3)
                            ic1.metric("Lowest method indication", money(comparison["lowest_indication_inr_cr"]))
                            ic2.metric("Highest method indication", money(comparison["highest_indication_inr_cr"]))
                            ratio = comparison.get("highest_to_lowest_ratio")
                            ic3.metric("Highest / lowest", f"{ratio:.2f}x" if ratio is not None else "N/A")
                            st.info(comparison["interpretation"])

                        st.markdown("#### What each method is telling us")
                        for item in insights.get("methods", []):
                            with st.expander(f"{item['method']} · {money(item['value_inr_cr'])} · {item['valuation_basis']}"):
                                st.write(item["what_it_measures"])
                                st.caption(item["main_driver"])

                        for explanation in insights.get("method_explanations", []):
                            st.markdown(f"**{explanation['title']}**")
                            st.write(explanation["detail"])

                        st.markdown("#### Key valuation drivers")
                        if insights.get("drivers"):
                            for driver in insights["drivers"]:
                                st.write(f"• {driver}")
                        else:
                            st.write("No additional method-specific drivers were returned.")

                        st.markdown("#### Risk and diligence flags")
                        for flag in insights.get("flags", []):
                            label = flag.get("level", "Review")
                            title = flag.get("title", "Review item")
                            detail = flag.get("detail", "")
                            if label == "High":
                                st.error(f"**{label}: {title}**\n\n{detail}")
                            elif label in ("Review", "Diligence"):
                                st.warning(f"**{label}: {title}**\n\n{detail}")
                            else:
                                st.info(f"**{label}: {title}**\n\n{detail}")

                        st.markdown("#### Analyst interpretation")
                        if client is None:
                            st.info("The AI analyst is taking a breather. The rule-based valuation insights above are calculated locally and remain available.")
                        else:
                            try:
                                with st.spinner("Preparing an interpretation of the calculated results..."):
                                    narrative = generate_ai_interpretation(client, insights, assessment)
                                if narrative:
                                    st.session_state["last_ai_narrative"] = narrative
                                    st.markdown(narrative)
                                else:
                                    st.session_state["last_ai_narrative"] = ""
                                    st.info("AI commentary was not returned. The rule-based insights above remain available.")
                            except Exception as interpretation_error:
                                st.session_state["last_ai_narrative"] = ""
                                st.info("Sorry, the data-centre coffee break is running long. AI commentary is unavailable; the Python-calculated insights above are still available.")
                                with st.expander("Technical details (optional)"):
                                    st.caption(str(interpretation_error))

                        with st.expander("Interpretation methodology and limitations"):
                            for limitation in insights.get("limitations", []):
                                st.write(f"• {limitation}")
                            st.caption("The analysis is decision support, not investment advice. Verify inputs and assumptions independently.")

                    with assumptions_tab:
                        st.subheader("Key assumptions entered")
                        assumptions = {
                            "Annual revenue (₹ Cr)": revenue,
                            "EV/Revenue multiple (x)": revenue_multiple,
                            "Debt (₹ Cr)": debt, "Cash (₹ Cr)": cash,
                            "Investment amount (₹ Cr)": investment_amount,
                            "Assumed exit equity value (₹ Cr)": exit_equity_value,
                            "Exit horizon (years)": investment_years,
                            "Required IRR (%)": required_irr,
                            "Future dilution (%)": dilution,
                        }
                        st.dataframe(pd.DataFrame({
                            "Assumption": list(assumptions.keys()),
                            "Input": list(assumptions.values()),
                        }), hide_index=True, use_container_width=True)
                        st.subheader("AI-identified information gaps")
                        missing = assessment.get("missing_information", [])
                        if missing:
                            for item in missing:
                                st.write(f"• {item}")
                        else:
                            st.success("The AI did not identify additional information gaps.")
                        st.caption(
                            "These are prompts for further diligence. Metrics such as ARR, CAC, LTV, churn and burn rate "
                            "are not automatically incorporated into the current valuation formulas."
                        )

                    with scenario_tab:
                        st.subheader("Explore how assumptions change the valuation")
                        st.caption("All monetary values are in ₹ crore. Python performs every calculation; edit assumptions to recalculate the scenarios.")
                        st.info("Revenue-method outputs are equity values. VC-method outputs are pre-money valuations. They are shown separately and must not be combined into one valuation range.")

                        st.markdown("### 1 · Operating and VC scenarios")
                        st.write("Set revenue growth, EV/Revenue multiple and exit equity value for each case. The revenue method grows the current annual revenue by one scenario period.")
                        scenario_cols = st.columns(3)
                        scenario_specs = [
                            ("Downside", -10.0, max(0.1, revenue_multiple - 1.0), max(0.01, exit_equity_value * 0.70)),
                            ("Base", 0.0, max(0.1, revenue_multiple), max(0.01, exit_equity_value)),
                            ("Upside", 20.0, max(0.1, revenue_multiple + 1.0), max(0.01, exit_equity_value * 1.30)),
                        ]
                        scenario_inputs = []
                        for col, (case_name, default_growth, default_multiple, default_exit) in zip(scenario_cols, scenario_specs):
                            with col:
                                st.markdown(f"**{case_name} case**")
                                growth_input = st.number_input(f"Revenue growth · {case_name} (%)", value=float(default_growth), min_value=-99.0, max_value=500.0, step=5.0, key=f"scenario_growth_{case_name}")
                                multiple_input = st.number_input(f"EV/Revenue · {case_name} (x)", value=float(default_multiple), min_value=0.1, max_value=100.0, step=0.5, key=f"scenario_multiple_{case_name}")
                                exit_input = st.number_input(f"Exit equity value · {case_name} (₹ Cr)", value=float(default_exit), min_value=0.01, step=1.0, key=f"scenario_exit_{case_name}")
                                scenario_inputs.append((case_name, growth_input, multiple_input, exit_input))

                        scenario_rows = []
                        scenario_errors = []
                        for case_name, growth_input, multiple_input, exit_input in scenario_inputs:
                            try:
                                result_case = calculate_operating_scenario(
                                    base_revenue=revenue, revenue_growth_pct=growth_input,
                                    ev_revenue_multiple=multiple_input, debt=debt, cash=cash,
                                    investment_amount=investment_amount, exit_equity_value=exit_input,
                                    investment_years=investment_years, required_irr_pct=required_irr,
                                    dilution_pct=dilution,
                                )
                                scenario_rows.append({"Scenario": case_name, **result_case})
                            except (ValueError, TypeError) as scenario_error:
                                scenario_errors.append(f"{case_name}: {scenario_error}")
                        scenario_rows_for_report = scenario_rows
                        if scenario_rows:
                            st.markdown("#### Scenario comparison")
                            st.dataframe(pd.DataFrame(scenario_rows), hide_index=True, use_container_width=True)
                            revenue_chart = pd.DataFrame({
                                "Equity value (₹ Cr)": [r["Equity value (₹ Cr)"] for r in scenario_rows]
                            }, index=[r["Scenario"] for r in scenario_rows])
                            st.bar_chart(revenue_chart, horizontal=True)
                            st.caption("Chart shows Revenue Multiple equity value only. VC pre-money values are provided separately in the table.")
                        for scenario_error in scenario_errors:
                            st.warning(scenario_error)

                        st.markdown("---")
                        st.markdown("### 2 · DCF forecast and sensitivity")
                        st.write("Enter your own annual FCFF forecast. These figures are not generated by AI or assumed by the app.")
                        # Keep sensitivity inputs inside a form so changing one field does not
                        # rerun the full dashboard. The 3x3 calculation runs only on submit.
                        with st.form("dcf_sensitivity_form"):
                            dcf_cols = st.columns(5)
                            fcff_values = []
                            for year, col in enumerate(dcf_cols, start=1):
                                with col:
                                    fcff_values.append(st.number_input(
                                        f"Year {year} FCFF (₹ Cr)", min_value=-100000.0,
                                        max_value=100000.0, value=0.0, step=1.0,
                                        key=f"scenario_fcff_y{year}"
                                    ))
                            dcf_c1, dcf_c2 = st.columns(2)
                            with dcf_c1:
                                scenario_wacc = st.number_input(
                                    "WACC (%)", min_value=0.1, max_value=100.0,
                                    value=20.0, step=0.5, key="scenario_dcf_wacc"
                                )
                            with dcf_c2:
                                scenario_growth = st.number_input(
                                    "Perpetual growth (%)", min_value=-50.0, max_value=50.0,
                                    value=4.0, step=0.5, key="scenario_dcf_growth"
                                )
                            run_dcf_sensitivity = st.form_submit_button(
                                "Calculate DCF and sensitivity", type="primary",
                                use_container_width=True
                            )
                        if run_dcf_sensitivity:
                            try:
                                dcf_scenario = calculate_dcf_sensitivity(
                                    fcff_values, scenario_wacc, scenario_growth, debt, cash
                                )
                                st.session_state["scenario_dcf_result"] = dcf_scenario
                            except (ValueError, TypeError) as dcf_error:
                                st.session_state.pop("scenario_dcf_result", None)
                                st.error(f"DCF could not be calculated: {dcf_error}")
                        dcf_scenario = st.session_state.get("scenario_dcf_result")
                        if dcf_scenario:
                            base_dcf = dcf_scenario["base_case"]
                            d1, d2, d3 = st.columns(3)
                            d1.metric("DCF enterprise value", money(base_dcf["Enterprise Value"]))
                            d2.metric("DCF equity value", money(base_dcf["Equity Value"]))
                            d3.metric("PV of terminal value", money(base_dcf["PV of Terminal Value"]))
                            st.markdown("**DCF sensitivity · Equity value (₹ Cr)**")
                            sensitivity_df = pd.DataFrame(
                                dcf_scenario["sensitivity"],
                            ).reindex(index=dcf_scenario["wacc_values"], columns=dcf_scenario["growth_values"])
                            sensitivity_df.index.name = "WACC (%)"
                            sensitivity_df.columns = [f"Growth {g:.1f}%" for g in sensitivity_df.columns]
                            st.dataframe(sensitivity_df, use_container_width=True)
                            st.caption("Each cell is recalculated by the Python DCF engine using the selected WACC and perpetual-growth combination. WACC must exceed perpetual growth.")

                        with st.expander("How the calculations work"):
                            st.markdown("""
                            - **Revenue method:** Scenario revenue = current revenue × (1 + growth). Enterprise value = scenario revenue × EV/Revenue. Equity value = enterprise value − debt + cash.
                            - **VC method:** Uses the existing dilution-adjusted VC formula with the scenario's user-entered exit equity value, investment, horizon, required IRR and dilution.
                            - **DCF:** Discounts each annual FCFF at WACC, adds the discounted Gordon Growth terminal value, then subtracts debt and adds cash.
                            - **Sensitivity:** Repeats the DCF calculation for a 3 × 3 grid of WACC and perpetual-growth assumptions.
                            """)

                    all_warnings = report.get("Warnings", [])
                    if all_warnings:
                        st.markdown("---")
                        st.subheader("Engine warnings")
                        for warning in all_warnings:
                            st.warning(warning)

                    download_payload = {
                        "AI assessment": assessment,
                        "Validation": validation,
                        "Financial report": report,
                        "Assumptions": assumptions,
                    }
                    st.download_button(
                        "Download valuation output (JSON)",
                        data=json.dumps(download_payload, indent=2, default=str),
                        file_name=f"{startup_name.strip().replace(' ', '_')}_valuation_report.json",
                        mime="application/json",
                    )
                    try:
                        pdf_payload = {
                            "company": report.get("Company", startup_name),
                            "stage": report.get("Stage", stage),
                            "assessment": assessment,
                            "financial_report": report,
                            "assumptions": assumptions,
                            "insights": build_valuation_insights(report, assessment),
                            "scenario_rows": scenario_rows_for_report,
                            "dcf_scenario": st.session_state.get("scenario_dcf_result"),
                            "peer_rows": st.session_state.get("peer_research_rows", []),
                            "ai_narrative": st.session_state.get("last_ai_narrative", ""),
                        }
                        pdf_bytes = build_valuation_pdf(pdf_payload)
                        st.download_button(
                            "Download professional valuation report (PDF)",
                            data=pdf_bytes,
                            file_name=f"{startup_name.strip().replace(' ', '_')}_startupsVAL_report.pdf",
                            mime="application/pdf",
                            type="primary",
                            use_container_width=True,
                        )
                        st.caption("PDF figures are generated from the Python valuation outputs and the assumptions entered in this session.")
                    except Exception as pdf_error:
                        st.error(f"PDF report could not be generated: {pdf_error}")
                    with st.expander("Technical output · Full JSON"):
                        st.json(download_payload)

        except Exception as error:
            st.error(f"Analysis could not be completed: {error}")

if page == "Analyse a startup":
    with st.expander("About startupsVAL · Scope and limitations"):
        st.write(
            "startupsVAL combines AI-assisted business assessment with deterministic financial calculations. "
            "The AI layer classifies the business and recommends valuation methods; the Python engine performs "
            "the calculations using user-supplied inputs."
        )
        st.markdown("""
        **Current prototype limitations**
        - Comparable-company multiples must be supplied by the user; they are not automatically researched or verified.
        - AI-identified metrics such as ARR, CAC, LTV, churn and burn rate are informational prompts, not currently inputs to the valuation formulas.
        - Valuations are indicative and sensitive to assumptions; they are not investment recommendations.
        """)


# ------------------------------ GLOBAL FOOTER ------------------------------
st.markdown("""
<div class="sv-footer">
  <div class="sv-footer-title">startups<span>VAL</span></div>
  <div style="color:#AEBED2;margin:.35rem 0 .9rem">Startup intelligence · Financial analytics · Valuation</div>
  <div style="font-weight:750;color:#E8EEF7;margin-bottom:.45rem">Academic project by Study Group 11, IIM Shillong</div>
  <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:.35rem;color:#AEBED2;font-size:.88rem">
    <div>Gawali Mayur Milind</div><div>Jayanth P Talkad</div><div>Dhvaritha Ravisankar</div><div>K.Guru Krishna Sathwik</div><div>Shivangi Prakash</div>
  </div>
  <div style="border-top:1px solid rgba(151,177,205,.17);margin-top:1.15rem;padding-top:.8rem;color:#8293AA;font-size:.76rem">
    IIM Shillong · Umsawli, Shillong, Meghalaya, India<br>
    © 2026 startupsVAL · Academic prototype. Valuations are indicative and not investment advice.
  </div>
</div>
""", unsafe_allow_html=True)
