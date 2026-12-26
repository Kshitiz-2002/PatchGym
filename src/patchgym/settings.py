"""Settings: fixed ones for every run, and those read from .env."""

import os
from pathlib import Path

from pydantic import BaseModel

from patchgym.tasks import REPO_ROOT

TEMPERATURE = 1.0
MAX_OUTPUT_TOKENS = 8192  # per call, including thinking tokens


class EnvSettings(BaseModel):
    gemini_api_key: str = ""
    gemini_model: str = ""
    daily_call_cap: int = 150
    min_seconds_between_calls: float = 6
    price_input_per_m: float = 0
    price_output_per_m: float = 0


def load_settings(path: Path = REPO_ROOT / ".env") -> EnvSettings:
    """Values from .env. Variables of the process win over the file."""
    values: dict[str, str] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            name, separator, value = line.partition("=")
            if separator and not name.strip().startswith("#"):
                values[name.strip().lower()] = value.strip().strip("\"'")
    for name in EnvSettings.model_fields:
        if name.upper() in os.environ:
            values[name] = os.environ[name.upper()]
    return EnvSettings.model_validate({name: value for name, value in values.items() if value})
