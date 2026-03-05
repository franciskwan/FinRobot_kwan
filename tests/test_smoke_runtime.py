from __future__ import annotations

from finrobot_research.cli import _build_parser
from finrobot_research.data_sources import normalize_ticker


def test_cli_parser_contains_run_report() -> None:
    parser = _build_parser()
    args = parser.parse_args(["run-report", "--ticker", "NVDA", "--market", "US", "--mock"])
    assert args.command == "run-report"
    assert args.ticker == "NVDA"


def test_hk_ticker_normalization() -> None:
    assert normalize_ticker("700", "HK") == "0700.HK"
    assert normalize_ticker("0700.HK", "HK") == "0700.HK"
