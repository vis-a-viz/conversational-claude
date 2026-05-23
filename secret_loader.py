# secrets.py
# Loads credentials from secrets.json in the same directory.
# Expected format: { "anthropic-api-key": "sk-ant-..." }

import json
import os

_SECRETS_PATH = os.path.join(os.path.dirname(__file__), "secrets.json")

def get(key: str) -> str:
    """Return the value for key from secrets.json, raising clearly if missing."""
    try:
        with open(_SECRETS_PATH, "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(
            f"secrets.json not found at {_SECRETS_PATH}. "
            "Create it with: {\"anthropic-api-key\": \"sk-ant-...\"}"
        )
    if key not in data:
        raise KeyError(f"Key '{key}' not found in secrets.json")
    return data[key]