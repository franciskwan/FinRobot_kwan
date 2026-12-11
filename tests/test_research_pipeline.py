from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pytest

from finrobot_research._mocks import MockDataSource
from finrobot_research.config import ResearchAgentConfig, STRICT_NON_ADVISORY_DISCLAIMER
from finrobot_research.pipeline import ReportInput, run_research_report


@dataclass
class FakeResult:
    content: str
    used_model: str
    attempts: list[str]


class FakeLLMClient:
    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        primary_model: str,
        fallback_models: list[str] | None = None,
        temperature: float = 0.2,
    ) -> FakeResult:
        _ = system_prompt, user_prompt, fallback_models, temperature
        return FakeResult(
            content="## Company Overview\nMock analysis output.",
            used_model="gemini_fallback_fast",
            attempts=[primary_model, "gemini_fallback_fast"],
        )


def test_report_generation_mock_path(tmp_path: Path) -> None:
    config = ResearchAgentConfig(
        default_model="research_default",
        markets=["US", "HK"],
        output_dir=str(tmp_path / "reports"),
        disclaimer_mode="strict_non_advisory",
        data_provider="yfinance_free",
        template_path="finrobot_research/templates/report.md.j2",
        litellm_base_url="http://127.0.0.1:4000/v1",
        litellm_timeout_seconds=30,
        model_aliases={
            "research_default": ["research_default", "gemini_fallback_fast", "gemini_fallback_quality"]
        },
    )
    output = run_research_report(
        report_input=ReportInput(
            ticker="NVDA",
            market="US",
            as_of_date="2026-03-05",
            model_alias="research_default",
        ),
        config=config,
        data_source=MockDataSource(),
        llm_client=FakeLLMClient(),
    )
    markdown = Path(output.markdown_path).read_text(encoding="utf-8")
    metadata = json.loads(Path(output.metadata_json).read_text(encoding="utf-8"))

    assert "NVDA" in markdown
    assert STRICT_NON_ADVISORY_DISCLAIMER in markdown
    assert metadata["used_model"] == "gemini_fallback_fast"
    assert any("fallback" in item.lower() for item in output.warnings)


def test_unsupported_market_rejected(tmp_path: Path) -> None:
    config = ResearchAgentConfig(
        default_model="research_default",
        markets=["US", "HK"],
        output_dir=str(tmp_path / "reports"),
        disclaimer_mode="strict_non_advisory",
        data_provider="yfinance_free",
        template_path="finrobot_research/templates/report.md.j2",
        litellm_base_url="http://127.0.0.1:4000/v1",
        litellm_timeout_seconds=30,
        model_aliases={},
    )
    with pytest.raises(ValueError, match="Unsupported market"):
        run_research_report(
            report_input=ReportInput(
                ticker="7203",
                market="JP",
                as_of_date="2026-03-05",
            ),
            config=config,
            data_source=MockDataSource(),
            llm_client=FakeLLMClient(),
        )
