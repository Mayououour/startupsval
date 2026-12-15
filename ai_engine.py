"""Gemini-assisted startup assessment with transient-error retries.

Financial calculations remain in the deterministic Python valuation engine.
This module only classifies the business and recommends methods.
"""
import json
import time


def assess_startup_with_ai(description, client, max_attempts=3):
    """Assess a startup with Gemini, retrying temporary service failures."""
    prompt = f"""
    You are a startup investment analyst. Analyse this startup description:
    {description}

    Identify industry, business model, stage (pre-revenue, early-revenue, growth),
    suitable valuation methods (scorecard, revenue, vc, dcf), reasoning and missing
    information. Do not invent financial figures, multiples, cash flows, exit values,
    or claim to have researched competitors. Return only valid JSON with keys:
    industry, business_model, stage, recommended_methods, reasoning,
    missing_information, confidence.
    """
    last_error = None
    for attempt in range(max_attempts):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            if not getattr(response, "text", None):
                raise ValueError("Gemini returned an empty response.")
            result = json.loads(response.text)
            required = {"industry", "business_model", "stage", "recommended_methods",
                        "reasoning", "missing_information", "confidence"}
            if not required.issubset(result):
                raise ValueError("Gemini response is missing required assessment fields.")
            return result
        except Exception as exc:
            last_error = exc
            message = str(exc).lower()
            transient = any(token in message for token in
                            ("503", "unavailable", "429", "resource_exhausted",
                             "rate limit", "500", "502", "504", "deadline", "timeout"))
            if not transient or attempt == max_attempts - 1:
                raise
            time.sleep(1.5 * (2 ** attempt))
    raise last_error
