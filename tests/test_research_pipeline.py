from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from finrobot_research.config import ResearchAgentConfig, STRICT_NON_ADVISORY_DISCLAIMER
from finrobot_research.data_sources import MarketSnapshot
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


class FakeDataSource:
    def fetch_snapshot(self, ticker: str, market: str) -> MarketSnapshot:
        payload = json.loads(Path("tests/fixtures/mock_snapshot.json").read_text(encoding="utf-8"))
        payload["ticker"] = ticker
        payload["market"] = market
        return MarketSnapshot(
            ticker=payload["ticker"],
            market=payload["market"],
            normalized_symbol=payload["symbol"],
            as_of_date=payload["as_of_date"],
            company_name=payload["company_name"],
            currency=payload["currency"],
            last_close=payload["last_close"],
            return_1m_pct=payload["return_1m_pct"],
            return_3m_pct=payload["return_3m_pct"],
            market_cap=payload["market_cap"],
            trailing_pe=payload["trailing_pe"],
            summary=payload["summary"],
            headlines=payload["headlines"],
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
        data_source=FakeDataSource(),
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
    try:
        run_research_report(
            report_input=ReportInput(
                ticker="7203",
                market="JP",
                as_of_date="2026-03-05",
            ),
            config=config,
            data_source=FakeDataSource(),
            llm_client=FakeLLMClient(),
        )
        raise AssertionError("Expected ValueError for unsupported market")
    except ValueError as exc:
        assert "Unsupported market" in str(exc)
