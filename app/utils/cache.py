import json
from pathlib import Path
from typing import Any, Dict

_CACHE_DIR = Path(".roadtrip_cache")


def load_cache(name: str) -> Dict[str, Any]:
    path = _CACHE_DIR / name
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_cache(name: str, data: Dict[str, Any]) -> None:
    path = _CACHE_DIR / name
    try:
        _CACHE_DIR.mkdir(exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        return
