import json
from datetime import datetime
from pathlib import Path

FILE = Path(__file__).resolve().parent / "agent_memory.json"

DEFAULT_MEMORY = {
    "medical": {},
    "nutrition": {},
    "fitness": {},
    "risk": {},
}


def _load_all():
    if not FILE.exists():
        return DEFAULT_MEMORY.copy()

    try:
        content = FILE.read_text(encoding="utf-8").strip()
        if not content:
            return DEFAULT_MEMORY.copy()
        payload = json.loads(content)
        merged = DEFAULT_MEMORY.copy()
        merged.update(payload if isinstance(payload, dict) else {})
        return merged
    except (OSError, json.JSONDecodeError):
        return DEFAULT_MEMORY.copy()


def _save_all(memory_map):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(memory_map, indent=2), encoding="utf-8")


def load_agent_memory(agent_name):
    memory_map = _load_all()
    return memory_map.get(agent_name, {})


def update_agent_memory(agent_name, query, profile, response_summary, confidence=None, rationale=None):
    memory_map = _load_all()
    memory_map[agent_name] = {
        "last_updated": datetime.now().isoformat(timespec="seconds"),
        "last_query": query,
        "profile_snapshot": {
            "goal": profile.get("goal"),
            "sleep": profile.get("sleep"),
            "steps": profile.get("steps"),
            "age": profile.get("age"),
        },
        "response_summary": response_summary,
        "confidence": confidence,
        "rationale": rationale,
    }
    _save_all(memory_map)
