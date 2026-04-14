import json
from typing import Any, Callable

from crewai import Agent, Crew, LLM, Process, Task

from config import CREWAI_MODEL, CREWAI_TIMEOUT_SECONDS, GEMINI_API_KEY
from utils.gemini import generate_response, generate_specialist_json


def _extract_json(raw: str) -> Any:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(raw[start : end + 1])
        raise


def _build_llm() -> LLM:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY must be set before running CrewAI agents.")

    return LLM(
        model=CREWAI_MODEL,
        provider="gemini",
        api_key=GEMINI_API_KEY,
        timeout=CREWAI_TIMEOUT_SECONDS,
    )


def run_structured_crew_agent(
    *,
    specialist: str,
    role: str,
    goal: str,
    backstory: str,
    profile: dict[str, Any],
    query: str,
    context: list[str],
    schema_hint: str,
    fallback_builder: Callable[[], dict[str, Any]],
) -> dict[str, Any]:
    prompt_context = json.dumps(
        {
            "profile": profile,
            "query": query,
            "context": context,
            "schema_hint": schema_hint,
        },
        indent=2,
        default=str,
    )

    try:
        llm = _build_llm()
        agent = Agent(
            role=role,
            goal=goal,
            backstory=backstory,
            llm=llm,
            verbose=False,
            allow_delegation=False,
            cache=False,
        )
        task = Task(
            description=(
                f"You are the {specialist}. Analyze the user profile, query, and context, "
                "then return JSON only. No markdown, no code fences, no extra prose.\n\n"
                f"{prompt_context}"
            ),
            expected_output=(
                "A single JSON object that matches the provided schema hint and contains "
                "only the response fields required by the app."
            ),
            agent=agent,
            markdown=False,
        )
        crew = Crew(
            agents=[agent],
            tasks=[task],
            process=Process.sequential,
            verbose=False,
            memory=False,
        )
        result = crew.kickoff()
        raw_output = getattr(result, "raw", "") or str(result)
        payload = _extract_json(raw_output)
        if isinstance(payload, dict):
            return payload
    except Exception:
        pass

    try:
        payload = generate_specialist_json(
            specialist=specialist,
            profile=profile,
            query=query,
            context=context,
            schema_hint=schema_hint,
        )
        if isinstance(payload, dict):
            return payload
    except Exception:
        pass

    return fallback_builder()


def run_text_crew_agent(
    *,
    specialist: str,
    role: str,
    goal: str,
    backstory: str,
    profile: dict[str, Any],
    query: str,
    context: list[str],
) -> str:
    prompt_context = json.dumps(
        {
            "profile": profile,
            "query": query,
            "context": context,
        },
        indent=2,
        default=str,
    )

    try:
        llm = _build_llm()
        agent = Agent(
            role=role,
            goal=goal,
            backstory=backstory,
            llm=llm,
            verbose=False,
            allow_delegation=False,
            cache=False,
        )
        task = Task(
            description=(
                f"You are the {specialist}. Produce a concise clinical summary and practical guidance.\n\n"
                f"{prompt_context}\n\n"
                "Return plain markdown without bullets that rely on hidden context."
            ),
            expected_output="A concise markdown response with practical next steps and safety caveat.",
            agent=agent,
            markdown=True,
        )
        crew = Crew(
            agents=[agent],
            tasks=[task],
            process=Process.sequential,
            verbose=False,
            memory=False,
        )
        result = crew.kickoff()
        raw_output = getattr(result, "raw", "") or str(result)
        if raw_output.strip():
            return raw_output.strip()
    except Exception:
        pass

    return generate_response(query, context, profile)