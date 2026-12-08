"""Loads system configuration and credentials.

Model names and endpoints live in config.json (SRS 3.4.3); API tokens come
from environment variables or a gitignored .env file (SRS 3.5).
"""

import json
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.json"
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"

REQUIRED_MODEL_KEYS = ("image_generation", "text_generation", "image_analysis")


class ConfigError(Exception):
    """Raised when configuration or credentials are missing or invalid."""


def load_config(path=DEFAULT_CONFIG_PATH):
    path = Path(path)

    try:
        with open(path, "r", encoding="utf-8") as file:
            config = json.load(file)
    except FileNotFoundError:
        raise ConfigError(f"Configuration file not found: {path}")
    except json.JSONDecodeError as error:
        raise ConfigError(f"Configuration file {path} is not valid JSON: {error}")

    ai = config.get("ai")
    if not isinstance(ai, dict):
        raise ConfigError("Configuration is missing the 'ai' section")

    models = ai.get("models")
    if not isinstance(models, dict):
        raise ConfigError("Configuration is missing 'ai.models'")

    missing = [key for key in REQUIRED_MODEL_KEYS if not models.get(key)]
    if missing:
        raise ConfigError(
            "Configuration is missing model names for: " + ", ".join(missing)
        )

    return config


def load_env_file(path=DEFAULT_ENV_PATH):
    """Read KEY=VALUE lines from a .env file into os.environ.

    Variables already set in the environment take priority.
    """
    path = Path(path)
    if not path.exists():
        return

    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)


def get_api_token(env_var, env_path=DEFAULT_ENV_PATH):
    load_env_file(env_path)
    token = os.environ.get(env_var)

    if not token:
        raise ConfigError(
            f"API token not found. Set the {env_var} environment variable "
            f"or add {env_var}=... to a .env file in the project root "
            f"(see .env.example)."
        )

    return token
