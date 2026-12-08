
import json

import pytest

from config import ConfigError, get_api_token, load_config, load_env_file


def write_config(tmp_path, config):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config))
    return path


def valid_config():
    return {
        "ai": {
            "provider": "huggingface",
            "models": {
                "image_generation": "img-model",
                "text_generation": "text-model",
                "image_analysis": "vision-model"
            }
        }
    }


def test_project_config_file_is_valid():
    # The real config.json shipped with the project must load.
    config = load_config()

    assert config["ai"]["models"]["image_generation"]


def test_load_valid_config(tmp_path):
    path = write_config(tmp_path, valid_config())

    config = load_config(path)

    assert config["ai"]["models"]["text_generation"] == "text-model"


def test_missing_config_file(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "nope.json")


def test_invalid_json(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{ not json")

    with pytest.raises(ConfigError):
        load_config(path)


def test_missing_model(tmp_path):
    config = valid_config()
    del config["ai"]["models"]["image_analysis"]
    path = write_config(tmp_path, config)

    with pytest.raises(ConfigError, match="image_analysis"):
        load_config(path)


def test_token_from_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("TEST_TOKEN", "abc123")

    assert get_api_token("TEST_TOKEN", env_path=tmp_path / ".env") == "abc123"


def test_token_from_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("TEST_TOKEN", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("# comment\nTEST_TOKEN=\"from-file\"\n")

    assert get_api_token("TEST_TOKEN", env_path=env_file) == "from-file"
    monkeypatch.delenv("TEST_TOKEN", raising=False)


def test_environment_overrides_env_file(tmp_path, monkeypatch):
    monkeypatch.setenv("TEST_TOKEN", "from-env")
    env_file = tmp_path / ".env"
    env_file.write_text("TEST_TOKEN=from-file\n")

    load_env_file(env_file)

    assert get_api_token("TEST_TOKEN", env_path=env_file) == "from-env"


def test_missing_token(tmp_path, monkeypatch):
    monkeypatch.delenv("TEST_TOKEN", raising=False)

    with pytest.raises(ConfigError, match="TEST_TOKEN"):
        get_api_token("TEST_TOKEN", env_path=tmp_path / ".env")
