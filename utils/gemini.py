from functools import lru_cache
import json
from typing import Any

from google import genai
from config import CREWAI_MODEL, GEMINI_API_KEY


@lru_cache(maxsize=1)
def get_client():
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY must be set before generating advice.")

    return genai.Client(api_key=GEMINI_API_KEY)


def _call_model(prompt):
    client = get_client()
    response = client.models.generate_content(
        model=CREWAI_MODEL,
        contents=prompt,
    )
    return response.text.strip() if response.text else ""


def _extract_json(raw: str) -> Any:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(raw[start : end + 1])
        raise


def generate_specialist_response(specialist, profile, query, context=None, output_contract=None):
    context = context or []
    output_contract = output_contract or "Return concise markdown."

    prompt = f"""
You are an enterprise-grade {specialist} agent for a digital health platform.

Rules:
- Be practical, specific, and human.
- Never provide diagnosis.
- If red-flag symptoms exist, clearly recommend urgent in-person medical care.
- Keep answers short but actionable.

User Profile:
{profile}

Question:
{query}

Knowledge Context:
{context}

Output Contract:
{output_contract}
"""

    return _call_model(prompt) or "No response returned."


def generate_specialist_json(specialist, profile, query, context, schema_hint):
    prompt = f"""
You are an enterprise-grade {specialist} agent for a digital health platform.

Rules:
- Never provide diagnosis.
- If urgent symptoms are present, include escalation text.
- Output JSON only. No markdown, no prose outside JSON.

User Profile:
{profile}

Question:
{query}

Knowledge Context:
{context}

JSON Schema Hint:
{schema_hint}
"""

    return _extract_json(_call_model(prompt))


def generate_response(query, context, profile):
    return generate_specialist_response(
        specialist="clinical guidance",
        profile=profile,
        query=query,
        context=context,
        output_contract="Return: 1) Summary 2) Practical steps for this week 3) Safety caveat.",
    )