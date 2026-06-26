"""
Durable fact store. One JSON file per fact in jarvis/memory/facts/.
Human-readable and hand-editable.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

FACTS_DIR = Path(__file__).parent / "facts"
FACTS_DIR.mkdir(exist_ok=True)


def _slug(key: str) -> str:
    return re.sub(r"[^a-z0-9_-]", "_", key.lower().strip())


def _path(key: str) -> Path:
    return FACTS_DIR / f"{_slug(key)}.json"


def save(key: str, value: str) -> None:
    now = datetime.now(timezone.utc).isoformat()
    p = _path(key)
    existing = {}
    if p.exists():
        existing = json.loads(p.read_text())
    existing.update({"key": key, "value": value, "updated_at": now})
    if "created_at" not in existing:
        existing["created_at"] = now
    p.write_text(json.dumps(existing, indent=2))


def delete(key: str) -> bool:
    p = _path(key)
    if p.exists():
        p.unlink()
        return True
    return False


def load_all() -> list[str]:
    """Return all stored facts as plain statements: 'key: value'."""
    facts = []
    for p in sorted(FACTS_DIR.glob("*.json")):
        try:
            data = json.loads(p.read_text())
            facts.append(f"{data['key']}: {data['value']}")
        except Exception:
            continue
    return facts


def list_keys() -> list[str]:
    keys = []
    for p in sorted(FACTS_DIR.glob("*.json")):
        try:
            data = json.loads(p.read_text())
            keys.append(data["key"])
        except Exception:
            continue
    return keys
