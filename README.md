# PulsePath

Cloud-backed health advice demo built with Streamlit, CrewAI, Gemini, and Qdrant.

## Documentation

- Full architecture and procedure guide: [docs/ARCHITECTURE_AND_PROCEDURE.md](docs/ARCHITECTURE_AND_PROCEDURE.md)

## What it does

- Builds a richer health profile (age, weight, height, sleep, steps, goal)
- Shows a dashboard with overall health score, readiness indicators, and trend line
- Retrieves health guidance from Qdrant Cloud
- Runs a CrewAI-style multi-agent workflow for medical, nutrition, fitness, and risk analysis
- Generates practical guidance with Gemini 3.1 Pro preview
- Produces a 7-day action plan from nutrition, fitness, and risk signals
- Saves advice history so you can review progress over time

## Quick Setup (Windows PowerShell)

1. Open this folder in PowerShell.
2. Create `.env` in the project root with:

```env
GEMINI_API_KEY=your_gemini_api_key
QDRANT_URL=your_qdrant_cloud_url
QDRANT_API_KEY=your_qdrant_api_key
QDRANT_COLLECTION_NAME=health_docs
# Optional
CREWAI_TIMEOUT_SECONDS=35
```

3. Install dependencies and run:

```powershell
uv sync
python main.py
```

Alternative run command:

```powershell
streamlit run app.py
```

## Setup

1. Create environment variables:
	- `GEMINI_API_KEY`
	- `CREWAI_TIMEOUT_SECONDS` is optional and defaults to `35`
	- `QDRANT_URL`
	- `QDRANT_API_KEY`
	- `QDRANT_COLLECTION_NAME` is optional and defaults to `health_docs`
2. Install dependencies with `uv sync`
3. Start the app with `streamlit run app.py` or `python main.py`

## Notes

- The app uses Qdrant Cloud, not local in-memory storage.
- The knowledge base is seeded only when the collection is empty.
- The Gemini response is framed as general guidance, not medical diagnosis.
- CrewAI coordinates the specialist agents and a synthesis step.
- Crew model is fixed to `gemini-3.1-pro-preview` in code.
- CrewAI tracing is disabled by default (`CREWAI_TRACING_ENABLED=false`) to avoid interactive trace prompts.
- Medical fallback uses direct Gemini generation (not another CrewAI retry) for faster recovery on transient failures.
- Advice history is stored in `memory/advice_history.json`.
