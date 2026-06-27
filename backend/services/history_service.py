import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from backend.config import settings


def _history_path() -> Path:
    return Path(settings.history_file)


def _load_raw() -> list[dict]:
    path = _history_path()
    if not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _save_raw(entries: list[dict]) -> None:
    path = _history_path()
    with path.open("w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def get_history() -> list[dict]:
    return _load_raw()


def clear_history() -> None:
    _save_raw([])


def add_entry(
    entry_type: str,
    request_summary: str,
    response_summary: str,
) -> dict:
    entry = {
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "type": entry_type,
        "request_summary": request_summary,
        "response_summary": response_summary,
    }
    entries = _load_raw()
    entries.insert(0, entry)
    entries = entries[: settings.max_history]
    _save_raw(entries)
    return entry
