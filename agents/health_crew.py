from agents.fitness_agent import fitness_agent
from agents.medical_agent import medical_agent
from agents.nutrition_agent import nutrition_agent
from agents.risk_agent import risk_agent
from agents.crew_runner import run_text_crew_agent


def run_health_crew(query, profile):
    medical = medical_agent(query, profile)
    nutrition = nutrition_agent(query, profile)
    fitness = fitness_agent(query, profile)
    risks = risk_agent(query, profile)

    synthesis_context = [
        f"Medical response: {medical.get('answer', '')}",
        f"Nutrition response: {nutrition.get('answer', '')}",
        f"Fitness response: {fitness.get('answer', '')}",
        f"Risk items: {'; '.join(risks.get('risks', []))}",
    ]

    crew_summary = run_text_crew_agent(
        specialist="health coordination and synthesis",
        role="Health Crew Coordinator",
        goal="Synthesize specialist outputs into a concise executive summary and top priorities for the user.",
        backstory="You are the final coordinating agent in a health advisory crew. You consolidate specialist recommendations without changing the specialist conclusions.",
        profile=profile,
        query=query,
        context=synthesis_context,
    )

    return {
        "medical": medical,
        "nutrition": nutrition,
        "fitness": fitness,
        "risks": risks,
        "summary": crew_summary,
    }