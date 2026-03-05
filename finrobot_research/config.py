from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


class ConfigError(RuntimeError):
    pass


STRICT_NON_ADVISORY_DISCLAIMER = (
    "This material is for research and educational purposes only and is not "
    "investment advice, an offer, or a recommendation to buy or sell any security."
)


@dataclass(slots=True)
class ResearchAgentConfig:
    default_model: str
    markets: list[str]
    output_dir: str
    disclaimer_mode: str
    data_provider: str
    template_path: str
    litellm_base_url: str
    litellm_timeout_seconds: int
    model_aliases: dict[str, list[str]]


def _read_yaml_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigError(f"Missing config file: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ConfigError(f"Invalid YAML root in {path}; expected object/map.")
    return data


def load_research_config(path: str | Path = "config/research_agent.yaml") -> ResearchAgentConfig:
    config_path = Path(path)
    raw = _read_yaml_file(config_path)
    litellm = raw.get("litellm", {})
    model_aliases = raw.get("model_aliases", {})

    return ResearchAgentConfig(
        default_model=raw.get("default_model", "research_default"),
        markets=list(raw.get("markets", ["US", "HK"])),
        output_dir=raw.get("output_dir", "artifacts/reports"),
        disclaimer_mode=raw.get("disclaimer_mode", "strict_non_advisory"),
        data_provider=raw.get("data_provider", "yfinance_free"),
        template_path=raw.get("template_path", "finrobot_research/templates/report.md.j2"),
        litellm_base_url=litellm.get("base_url", "http://127.0.0.1:4000/v1"),
        litellm_timeout_seconds=int(litellm.get("timeout_seconds", 120)),
        model_aliases={k: list(v) for k, v in model_aliases.items()},
    )


def load_env(required_for_live: bool = False) -> None:
    load_dotenv(override=False)
    if required_for_live and not os.getenv("GEMINI_API_KEY"):
        raise ConfigError(
            "GEMINI_API_KEY is required for live runs. Add it to `.env` or your shell environment."
        )
    if required_for_live and not os.getenv("LITELLM_MASTER_KEY"):
        raise ConfigError(
            "LITELLM_MASTER_KEY is required for LiteLLM auth. Add it to `.env` or your shell environment."
        )


def resolve_model_candidates(
    requested_model: str | None,
    config: ResearchAgentConfig,
) -> tuple[str, list[str]]:
    model_key = requested_model or config.default_model
    candidates = config.model_aliases.get(model_key)
    if candidates:
        return model_key, candidates
    return model_key, [model_key]


def resolve_output_dir(config: ResearchAgentConfig) -> Path:
    override = os.getenv("REPORT_OUTPUT_DIR")
    return Path(override or config.output_dir)


def resolve_default_model(config: ResearchAgentConfig) -> str:
    return os.getenv("REPORT_DEFAULT_MODEL", config.default_model)
