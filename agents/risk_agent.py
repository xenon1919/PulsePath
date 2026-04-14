from agents.crew_runner import run_structured_crew_agent
from memory.agent_memory import load_agent_memory, update_agent_memory


def risk_agent(query, profile):
    memory = load_agent_memory("risk")
    schema_hint = """
{
  "risks": ["max 5 short risk items"],
  "escalation": "string; include urgent care guidance only when needed",
  "confidence": 0.0,
  "rationale": "short reasoning",
  "memory_update": "short memory note"
}
"""

    def fallback_payload():
        fallback = []
        query_text = (query or "").lower()
        urgent_keywords = ["chest pain", "shortness of breath", "fainting", "severe bleeding", "confusion"]

        if any(keyword in query_text for keyword in urgent_keywords):
            fallback.append("Urgent symptoms detected. Seek immediate in-person medical care.")
        if float(profile.get("sleep", 0)) < 5:
            fallback.append("Sleep deprivation risk")
        if int(profile.get("steps", 0)) < 3000:
            fallback.append("Low activity risk")

        return {
            "risks": fallback,
            "confidence": 0.55,
            "rationale": "Fallback risk checks used because structured model output was unavailable.",
            "memory_update": "Fallback risk analysis used.",
        }

    payload = run_structured_crew_agent(
        specialist="clinical risk analyst",
        role="Clinical Risk Analyst",
        goal="Identify safety risks, escalation points, and practical guardrails without overcalling alarms.",
        backstory="You are a cautious risk analyst who favors conservative safety guidance and clear escalation when needed.",
        profile=profile,
        query=query,
        context=[f"Previous risk memory: {memory.get('response_summary', '')}"] if memory.get("response_summary") else [],
        schema_hint=schema_hint,
        fallback_builder=fallback_payload,
    )

    risks = payload.get("risks", []) if isinstance(payload, dict) else []
    escalation = payload.get("escalation", "") if isinstance(payload, dict) else ""
    confidence = payload.get("confidence", 0.65) if isinstance(payload, dict) else 0.65
    rationale = payload.get("rationale", "") if isinstance(payload, dict) else ""
    memory_update = payload.get("memory_update", "") if isinstance(payload, dict) else ""

    normalized = [str(item).strip() for item in risks if str(item).strip()]
    if escalation and escalation.strip():
        normalized.append(escalation.strip())

    result = {
        "risks": normalized[:6],
        "confidence": confidence,
        "rationale": rationale,
        "memory_update": memory_update or "Risk profile reviewed.",
    }
    update_agent_memory(
        "risk",
        query=query,
        profile=profile,
        response_summary=result["memory_update"],
        confidence=result["confidence"],
        rationale=result["rationale"],
    )
    return result