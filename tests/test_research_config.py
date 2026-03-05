from __future__ import annotations

from pathlib import Path

import pytest

from finrobot_research.config import ConfigError, load_env, load_research_config


def test_load_research_config_defaults() -> None:
    config = load_research_config("config/research_agent.yaml")
    assert config.default_model == "research_default"
    assert "US" in config.markets
    assert "HK" in config.markets
    assert config.template_path == "finrobot_research/templates/report.md.j2"


def test_missing_live_keys_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("LITELLM_MASTER_KEY", raising=False)
    with pytest.raises(ConfigError):
        load_env(required_for_live=True)


def test_template_exists() -> None:
    path = Path("finrobot_research/templates/report.md.j2")
    assert path.exists()
