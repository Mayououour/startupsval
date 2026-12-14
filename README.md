# StartupVal

AI-assisted startup valuation decision-support prototype.

## Included methods
- Revenue multiple, Scorecard, dilution-adjusted VC, FCFF/DCF
- DCF sensitivity analysis
- Comparable-company EV/Revenue calculations
- Financial validation and Gemini startup assessment

## Run locally
1. `pip install -r requirements.txt`
2. Create `.streamlit/secrets.toml` with `GEMINI_API_KEY = "your-key"`
3. Run `streamlit run app.py`

## Streamlit Community Cloud
Deploy `app.py` from this repository and add `GEMINI_API_KEY` in the app Secrets settings.

## Important
Valuations are indicative and depend on user-supplied assumptions and data. Comparable-company data must be independently sourced and verified. This prototype is not investment advice.
