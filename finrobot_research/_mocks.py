from __future__ import annotations

import json
from pathlib import Path

from .data_sources import MarketSnapshot


def _load_mock_snapshot(ticker: str, market: str) -> MarketSnapshot:
    fixture = Path("tests/fixtures/mock_snapshot.json")
    payload = json.loads(fixture.read_text(encoding="utf-8"))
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


class MockDataSource:
    def fetch_snapshot(self, ticker: str, market: str) -> MarketSnapshot:
        return _load_mock_snapshot(ticker, market)


class MockLLMClient:
    class _Result:
        def __init__(self, content: str, used_model: str, attempts: list[str]):
            self.content = content
            self.used_model = used_model
            self.attempts = attempts

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        primary_model: str,
        fallback_models: list[str] | None = None,
        temperature: float = 0.2,
    ) -> _Result:
        _ = system_prompt, user_prompt, fallback_models, temperature
        return self._Result(
            content=(
                "## Company Overview\n"
                "Mock mode generated this report for setup validation.\n\n"
                "## Key Bullish Catalysts\n- Strong product cycle\n\n"
                "## Key Bearish Risks\n- Valuation sensitivity"
            ),
            used_model=primary_model,
            attempts=[primary_model],
        )
