# PulsePath - Architecture and Procedure Guide

## 1) Purpose and scope

This project is a cloud-backed health guidance assistant that combines:
- Streamlit UI for profile collection and results display
- Qdrant Cloud retrieval for health knowledge context
- Gemini generation for specialist-style responses
- Multi-agent orchestration (medical, nutrition, fitness, risk)
- Local JSON persistence for profile, short-term agent memory, and advice history

The output is practical guidance, not diagnosis.

## 2) High-level architecture

The application follows a layered design:

1. UI layer (Streamlit)
- Collects user profile and query
- Displays health scores, specialist outputs, risks, and history

2. Orchestration layer
- Runs four specialist agents for each query
- Combines outputs into a single response page and a 7-day action plan

3. Retrieval layer (RAG)
- Embeds documents and user query using SentenceTransformer
- Queries Qdrant Cloud for top matching documents

4. Generation layer (LLM)
- Calls Gemini using strict JSON schema prompts for specialist outputs
- Falls back to simpler generation or deterministic rules when needed

5. Persistence layer (local JSON)
- Stores user profile snapshot
- Stores last memory summary per specialist
- Stores historical advice timeline

## 3) End-to-end runtime flow

### Startup sequence

1. `main.py` chooses the project virtual environment Python (`.venv/Scripts/python.exe`) if present.
2. It launches `streamlit run app.py`.
3. `app.py` validates execution context and exits if not launched via Streamlit.
4. `bootstrap_knowledge_base()` runs once (cached) to:
- Ensure Qdrant collection exists
- Seed default documents only if collection is empty

### User interaction sequence

1. User updates profile in the sidebar and saves it to `memory/profile.json`.
2. App computes readiness metrics:
- Sleep score
- Activity score
- Weight/BMI score
- Age score
- Composite overall score
3. User enters a health query and clicks Generate.
4. App calls all four agents:
- Medical agent
- Nutrition agent
- Fitness agent
- Risk agent
5. The app then runs a CrewAI synthesis step to combine the specialist outputs into a short executive summary.
6. Each agent:
- Loads its latest memory from `memory/agent_memory.json`
- Builds specialist prompt input (query + profile + optional memory + optional RAG context)
- Requests structured JSON from Gemini
- Applies fallback behavior on failure
- Persists new memory summary back to `memory/agent_memory.json`
7. UI renders:
- Medical guidance
- 7-day action plan (derived from nutrition + fitness + risks)
- Nutrition guidance
- Fitness guidance
- Risks and confidence metrics
- Retrieved context (from medical agent)
8. App stores a timeline entry in `memory/advice_history.json`.

## 4) Project structure and responsibilities

### Entry points

- `main.py`
  - Safe launcher that prefers project venv Python and starts Streamlit.

- `app.py`
  - Main UI and orchestration controller.
  - Owns profile form, metrics, tabs, action plan assembly, and history management.
  - Calls a CrewAI-backed orchestration layer for specialist outputs and synthesis.

- `agents/health_crew.py`
  - Coordinates the specialist agents.
  - Produces the crew summary used by the UI.

### Configuration

- `config.py`
  - Loads `.env` values with `python-dotenv`.
  - Normalizes Qdrant URL with default port `6333` when missing.
  - Sets `CREWAI_TRACING_ENABLED=false` by default to avoid interactive trace prompts.
  - Exposes:
    - `GEMINI_API_KEY`
    - `CREWAI_MODEL` (fixed to `gemini-3.1-pro-preview`)
    - `CREWAI_TIMEOUT_SECONDS` (default `35`)
    - `QDRANT_URL`
    - `QDRANT_API_KEY`
    - `COLLECTION_NAME`

### Agents

- `agents/medical_agent.py`
  - Uses RAG search results + prior memory.
  - Requests structured medical guidance JSON.
  - On model failure, falls back directly to `generate_response()` with retrieved context (no recursive CrewAI retry).

- `agents/nutrition_agent.py`
  - Uses prior nutrition memory (no RAG context).
  - Requests structured nutrition JSON.
  - On failure, uses goal-based deterministic nutrition fallback.

- `agents/fitness_agent.py`
  - Uses prior fitness memory (no RAG context).
  - Requests structured fitness JSON.
  - On failure, uses sleep-aware deterministic training fallback.

- `agents/risk_agent.py`
  - Uses prior risk memory.
  - Requests structured risk JSON with escalation text.
  - On failure, uses urgent keyword checks and profile thresholds.

### Memory and persistence

- `memory/profile.py`
  - Load/save merged profile defaults in `memory/profile.json`.

- `memory/agent_memory.py`
  - Keeps latest short memory per specialist in `memory/agent_memory.json`.
  - Persists timestamp, last query, profile snapshot, confidence, rationale, and summary.

- `memory/advice_history.json`
  - Stores historical advisor outputs for timeline review and export.

### Retrieval (RAG)

- `rag/embed.py`
  - Loads embedding model `all-MiniLM-L6-v2` once via cache.
  - Converts text to vector list.

- `rag/qdrant_db.py`
  - Creates Qdrant client and collection.
  - Seeds initial health docs when collection is empty.
  - Searches top-k relevant payload text for a query.

### LLM utilities

- `utils/gemini.py`
  - Initializes Gemini client lazily.
  - Runs text generation and JSON extraction.
  - Provides shared specialist prompt helpers and fallback path used when CrewAI calls fail.

## 5) Data contracts and payload shapes

### Specialist response contract (medical/nutrition/fitness)

Expected JSON keys:
- `answer` (string)
- `confidence` (0.0 to 1.0)
- `rationale` (short reasoning)
- `follow_up` (list of up to 3 questions)
- `memory_update` (short summary for memory)

If output is not a dictionary, each agent normalizes to a safe default dictionary.

### Risk response contract

Expected JSON keys:
- `risks` (list)
- `escalation` (string)
- `confidence`
- `rationale`
- `memory_update`

Risk output is normalized to a single `risks` list where `escalation` is appended when present.

### Agent memory record shape

Each specialist memory includes:
- `last_updated`
- `last_query`
- `profile_snapshot` (`goal`, `sleep`, `steps`, `age`)
- `response_summary`
- `confidence`
- `rationale`

## 6) Scoring logic in UI

`compute_health_scores(profile)` derives:
- Sleep score = scaled by 8-hour target
- Activity score = scaled by 10,000-step target
- BMI from weight and height
- Weight score from BMI bands
- Age score from coarse age bands
- Overall score weighted as:
  - 30% sleep
  - 30% activity
  - 25% weight/BMI
  - 15% age

## 7) Error handling and fallback behavior

### Qdrant connectivity

- Missing URL/API key raises runtime error.
- 403/forbidden-like responses are wrapped with a clear cloud key guidance message.
- App startup halts if Qdrant bootstrap fails.

### Gemini availability or schema failures

- Each agent catches exceptions and returns deterministic fallback payloads.
- Non-dict responses are coerced to safe dicts with default confidence.
- CrewAI calls use a request timeout (`CREWAI_TIMEOUT_SECONDS`) and fail fast into fallback paths.
- Medical fallback uses RAG context via `generate_response()` without re-entering CrewAI.

### JSON parsing robustness

- `_extract_json()` first attempts direct `json.loads`.
- If raw response contains extra text, it retries by slicing from first `{` to last `}`.

## 8) State and storage model

- Profile is persisted across sessions in `memory/profile.json`.
- Agent memory stores only latest summary per agent, not full conversation transcripts.
- Advice history appends full generated entries and can be:
  - Cleared from UI
  - Exported as JSON from UI

## 9) Dependencies and why they are used

From `pyproject.toml`:
- `streamlit`: UI and app runtime
- `google-genai`: Gemini API access
- `qdrant-client`: vector database cloud operations
- `sentence-transformers`: text embeddings for RAG
- `python-dotenv`: environment variable loading from `.env`
- `crewai`: primary orchestration layer for specialist agents and synthesis
- `google-generativeai`: installed but not actively used in current code paths

## 10) Configuration and environment variables

Required:
- `GEMINI_API_KEY`
- `QDRANT_URL`
- `QDRANT_API_KEY`

Optional:
- `CREWAI_TIMEOUT_SECONDS` (defaults to `35`)
- `QDRANT_COLLECTION_NAME` (defaults to `health_docs`)

Operational note:
- The app normalizes Qdrant URL to include port 6333 if omitted.
- Crew model is fixed in code to `gemini-3.1-pro-preview`.

## 11) Procedure to run and verify

### Local run

1. Create `.env` with required keys.
2. Install dependencies using your preferred workflow (`uv sync` is documented by the project).
3. Run:
- `streamlit run app.py`
- or `python main.py`

### Sanity checklist

1. Open app and confirm sidebar loads profile values.
2. Confirm knowledge docs count appears in sidebar.
3. Submit a query and verify all sections render:
- Medical
- 7-day action plan
- Nutrition
- Fitness
- Risks
4. Open History tab and verify new entry appears.
5. Export history JSON and verify content structure.

## 12) Current design constraints and tradeoffs

- Profile model is intentionally simple (no labs, meds, or condition history yet).
- Agent memory is last-summary only to keep persistence lightweight.
- RAG corpus is small by default and intended as starter content.
- Confidence values come from model output or deterministic fallback defaults.
- This is a guidance tool; escalation language is advisory and not diagnostic.

## 13) Extension guide

To add a new specialist agent:

1. Create `agents/<new_agent>.py` with:
- `load_agent_memory(...)`
- Specialist JSON schema prompt
- Fallback payload logic
- `update_agent_memory(...)`
2. Import and invoke in `app.py` generation block.
3. Add rendering section in UI and save outputs in history entry.
4. Optionally include RAG context if the new agent benefits from retrieval.

To enrich RAG corpus:

1. Pass custom docs into `insert_data(docs=[...])`.
2. Keep text concise and action oriented for better retrieval quality.

## 14) Safety and compliance notes

- The prompt rules instruct specialists not to diagnose.
- Risk agent includes urgent-care escalation when severe signals are detected.
- The UI labels BMI as contextual and not diagnostic.
- Any production deployment should add policy enforcement, logging, and human review controls before clinical use.

## 15) Quick reference map

- App entry and orchestration: `app.py`
- Runner: `main.py`
- Config and env parsing: `config.py`
- Agents: `agents/`
- Memory and profile storage: `memory/`
- Retrieval and Qdrant: `rag/`
- Gemini client and prompting: `utils/gemini.py`
