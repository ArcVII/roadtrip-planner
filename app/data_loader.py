from pathlib import Path
from typing import Any, Dict

import yaml

_BASE = Path(__file__).resolve().parent.parent / "data"


def _load_yaml(name: str) -> Dict[str, Any]:
    path = _BASE / name
    try:
        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        return {}
    except Exception:
        return {}


def load_fuel_baselines() -> dict:
    return _load_yaml("fuel_baselines.yml")


def load_cost_baselines() -> dict:
    return _load_yaml("cost_baselines.yml")


def load_climate_baselines() -> dict:
    return _load_yaml("climate_baselines.yml")


def load_foods() -> dict:
    return _load_yaml("foods.yml")
