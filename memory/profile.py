import json
from pathlib import Path

FILE = Path(__file__).resolve().parent / "profile.json"

DEFAULT_PROFILE = {
    "age": 25,
    "weight": 70,
    "height_cm": 170,
    "sleep": 7.0,
    "steps": 6000,
    "goal": "General wellness",
}


def _merge_with_defaults(profile):
    merged = DEFAULT_PROFILE.copy()
    merged.update(profile or {})
    return merged

def load_profile():
    if not FILE.exists():
        return DEFAULT_PROFILE.copy()

    try:
        with FILE.open("r", encoding="utf-8") as file_handle:
            content = file_handle.read().strip()
            if not content:
                return DEFAULT_PROFILE.copy()
            return _merge_with_defaults(json.loads(content))
    except (json.JSONDecodeError, IOError):
        return DEFAULT_PROFILE.copy()

def save_profile(profile):
    FILE.parent.mkdir(parents=True, exist_ok=True)

    with FILE.open("w", encoding="utf-8") as file_handle:
        json.dump(_merge_with_defaults(profile), file_handle, indent=2)