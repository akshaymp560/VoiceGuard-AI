import json
from pathlib import Path

from .models import Policy


DEFAULT_POLICY_PATH = Path(__file__).parent / "data" / "policies" / "default-1.0.0.json"


def load_policy(path: str | Path | None = None) -> Policy:
    selected_path = Path(path) if path is not None else DEFAULT_POLICY_PATH
    return Policy.model_validate_json(selected_path.read_text(encoding="utf-8"))


def policy_from_json(value: str) -> Policy:
    return Policy.model_validate(json.loads(value))


DEFAULT_POLICY = load_policy()

