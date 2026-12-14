import json

def assess_startup_with_ai(description, client):
    """Use Gemini to assess a startup. The API client is supplied by the app."""
    prompt = f"""
    You are a startup investment analyst.

    Analyse the following startup description.

    STARTUP DESCRIPTION:
    {description}

    Your responsibilities:

    1. Identify the business model and industry.
    2. Classify the startup into one of these stages:
       - pre-revenue
       - early-revenue
       - growth

    3. Recommend suitable valuation methods.

    Allowed methods:
       - scorecard
       - revenue
       - vc
       - dcf

    Methodology guidelines:

    Pre-revenue:
    Prefer scorecard.
    VC can be used only when credible exit assumptions exist.

    Early-revenue:
    Consider revenue multiples and VC method.
    DCF only when credible cash flow projections exist.

    Growth:
    Consider revenue multiples, DCF and VC method.
    Apply only when relevant inputs exist.

    4. Explain why these methods are suitable.
    5. Identify missing information.

    IMPORTANT:
    - Do not invent financial figures.
    - Do not invent revenue multiples.
    - Do not invent cash flows or exit valuations.
    - Do not claim to have researched competitors.
    - Do not recommend a method if essential information
      is unavailable.
    - Return only valid JSON.

    Required JSON structure:

    {{
      "industry": "industry name",
      "business_model": "business model",
      "stage": "pre-revenue, early-revenue or growth",
      "recommended_methods": ["method names"],
      "reasoning": "explanation",
      "missing_information": ["missing inputs"],
      "confidence": "high, medium or low"
    }}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={
            "response_mime_type": "application/json"
        }
    )

    return json.loads(response.text)
