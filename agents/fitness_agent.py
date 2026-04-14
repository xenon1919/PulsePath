from agents.crew_runner import run_structured_crew_agent
from memory.agent_memory import load_agent_memory, update_agent_memory


def fitness_agent(query, profile):
    memory = load_agent_memory("fitness")
    memory_context = []
    if memory.get("response_summary"):
        memory_context.append(f"Previous fitness memory: {memory['response_summary']}")

    schema_hint = """
{
  "answer": "concise markdown",
  "confidence": 0.0,
  "rationale": "short reasoning",
  "follow_up": ["up to 3 suggested next questions"],
  "memory_update": "short memory note"
}
"""

    def fallback_payload():
        sleep = float(profile.get("sleep", 7.0))
        if sleep < 6:
            return {
                "answer": "Prioritize recovery: low-intensity walks, mobility, and one light strength session.",
                "confidence": 0.68,
                "rationale": "Poor sleep shifts the priority to recovery and lower fatigue exposure.",
                "follow_up": ["What time should I train if sleep is poor?"],
                "memory_update": "Recovery-first training guidance used due to low sleep.",
            }
        return {
            "answer": "Use 3-4 weekly sessions combining strength, cardio, and mobility with progressive overload.",
            "confidence": 0.7,
            "rationale": "General fitness improves with balanced training stress and recovery.",
            "follow_up": ["How many hard sessions can I handle each week?"],
            "memory_update": "Balanced training guidance used.",
        }

    payload = run_structured_crew_agent(
        specialist="performance and fitness coach",
        role="Performance and Fitness Coach",
        goal="Create safe, actionable fitness guidance tailored to the user's profile and current query.",
        backstory="You are a careful strength and conditioning coach who balances progress, fatigue, and recovery.",
        profile=profile,
        query=query,
        context=memory_context,
        schema_hint=schema_hint,
        fallback_builder=fallback_payload,
    )

    if not isinstance(payload, dict):
        payload = {
            "answer": str(payload),
            "confidence": 0.5,
            "rationale": "Model returned a non-structured response.",
            "follow_up": [],
            "memory_update": "Non-structured response received.",
        }

    update_agent_memory(
        "fitness",
        query=query,
        profile=profile,
        response_summary=payload.get("memory_update") or payload.get("rationale") or payload.get("answer", ""),
        confidence=payload.get("confidence"),
        rationale=payload.get("rationale"),
    )

    return payload