from agents.crew_runner import run_structured_crew_agent
from memory.agent_memory import load_agent_memory, update_agent_memory


def nutrition_agent(query, profile):
    memory = load_agent_memory("nutrition")
    memory_context = []
    if memory.get("response_summary"):
        memory_context.append(f"Previous nutrition memory: {memory['response_summary']}")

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
        goal = str(profile.get("goal", "General wellness")).lower()
        if "fat" in goal:
            return {
                "answer": "Use a moderate calorie deficit, 1.6-2.2 g/kg protein, and mostly whole foods.",
                "confidence": 0.7,
                "rationale": "Goal indicates fat loss, so energy balance and protein prioritization are the main levers.",
                "follow_up": ["How many meals per day should I eat?"],
                "memory_update": "Fat-loss oriented nutrition guidance used.",
            }
        if "muscle" in goal:
            return {
                "answer": "Use a slight calorie surplus, high protein, and distribute meals around training.",
                "confidence": 0.7,
                "rationale": "Goal indicates muscle gain, so protein distribution and a small surplus support adaptation.",
                "follow_up": ["Should I adjust carbs around workouts?"],
                "memory_update": "Muscle-gain nutrition guidance used.",
            }
        return {
            "answer": "Use balanced meals: lean protein, vegetables, high-fiber carbs, healthy fats, and hydration.",
            "confidence": 0.65,
            "rationale": "General wellness benefits from consistency and balanced macros.",
            "follow_up": ["What is a good grocery list for this week?"],
            "memory_update": "General wellness nutrition guidance used.",
        }

    payload = run_structured_crew_agent(
        specialist="nutrition strategist",
        role="Nutrition Strategist",
        goal="Create practical nutrition guidance that fits the user's goal, profile, and query.",
        backstory="You are a pragmatic nutrition strategist who emphasizes consistency, protein adequacy, and sustainable habits.",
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
        "nutrition",
        query=query,
        profile=profile,
        response_summary=payload.get("memory_update") or payload.get("rationale") or payload.get("answer", ""),
        confidence=payload.get("confidence"),
        rationale=payload.get("rationale"),
    )

    return payload