from agents.crew_runner import run_structured_crew_agent
from memory.agent_memory import load_agent_memory, update_agent_memory
from rag.qdrant_db import search
from utils.gemini import generate_response

def medical_agent(query, profile):
    context = search(query)
    memory = load_agent_memory("medical")
    extended_context = context[:]
    if memory.get("response_summary"):
        extended_context.append(f"Previous medical memory: {memory['response_summary']}")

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
        # Direct fallback avoids recursive CrewAI retries when upstream calls are timing out.
        answer = generate_response(query=query, context=extended_context, profile=profile)
        return {
            "answer": answer,
            "confidence": 0.62,
            "rationale": "Fallback clinical summary generated from retrieved context and profile.",
            "follow_up": ["What matters most in the next 72 hours?"],
            "memory_update": "Fallback summary used; revisit after next query.",
        }

    payload = run_structured_crew_agent(
        specialist="clinical reasoning and care navigation",
        role="Clinical Reasoning Specialist",
        goal="Summarize context into practical, safety-first guidance without diagnosing.",
        backstory="You are a conservative clinical navigator who emphasizes safe next steps and escalation when needed.",
        profile=profile,
        query=query,
        context=extended_context,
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
        "medical",
        query=query,
        profile=profile,
        response_summary=payload.get("memory_update") or payload.get("rationale") or payload.get("answer", ""),
        confidence=payload.get("confidence"),
        rationale=payload.get("rationale"),
    )

    payload["context"] = context
    return payload