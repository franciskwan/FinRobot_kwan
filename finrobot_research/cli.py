from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from .config import ConfigError, load_env, load_research_config
from .data_sources import MarketSnapshot
from .pipeline import ReportInput, run_research_report


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="FinRobot research report CLI.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_report = subparsers.add_parser("run-report", help="Generate one research report.")
    run_report.add_argument("--ticker", required=True, help="Ticker symbol, e.g. NVDA or 0700.HK")
    run_report.add_argument("--market", required=True, choices=["US", "HK"], help="Market code")
    run_report.add_argument("--out", default=None, help="Output markdown path")
    run_report.add_argument("--model", default=None, help="Model alias or model name")
    run_report.add_argument(
        "--config",
        default="config/research_agent.yaml",
        help="Path to research agent YAML config",
    )
    run_report.add_argument(
        "--mock",
        action="store_true",
        help="Run without live key checks (for local dry runs/tests).",
    )
    return parser


class _MockDataSource:
    def fetch_snapshot(self, ticker: str, market: str) -> MarketSnapshot:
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


class _MockLLMClient:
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


def _run_report_command(args: argparse.Namespace) -> int:
    config = load_research_config(args.config)
    load_env(required_for_live=not args.mock)
    report_input = ReportInput(
        ticker=args.ticker,
        market=args.market,
        as_of_date=date.today().isoformat(),
        model_alias=args.model or os.getenv("REPORT_DEFAULT_MODEL"),
        output_path=args.out,
    )
    if args.mock:
        output = run_research_report(
            report_input,
            config=config,
            data_source=_MockDataSource(),
            llm_client=_MockLLMClient(),
        )
    else:
        output = run_research_report(report_input, config=config)
    print(f"Report written: {output.markdown_path}")
    print(f"Metadata written: {output.metadata_json}")
    if output.warnings:
        print("Warnings:")
        for warning in output.warnings:
            print(f"- {warning}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "run-report":
            return _run_report_command(args)
        parser.error(f"Unsupported command: {args.command}")
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"Execution error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
