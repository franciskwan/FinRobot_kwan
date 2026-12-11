from __future__ import annotations

import argparse
import os
import sys
from datetime import date

from ._mocks import MockDataSource, MockLLMClient
from .config import ConfigError, load_env, load_research_config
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
            data_source=MockDataSource(),
            llm_client=MockLLMClient(),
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
