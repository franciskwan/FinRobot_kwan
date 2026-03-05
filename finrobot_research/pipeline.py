from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Protocol

from jinja2 import Template

from .config import (
    STRICT_NON_ADVISORY_DISCLAIMER,
    ResearchAgentConfig,
    resolve_default_model,
    resolve_model_candidates,
    resolve_output_dir,
)
from .data_sources import YahooFinanceDataSource
from .llm import LiteLLMChatClient
from .prompts import build_system_prompt, build_user_prompt


class DataSourceProtocol(Protocol):
    def fetch_snapshot(self, ticker: str, market: str):
        ...


class LLMClientProtocol(Protocol):
    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        primary_model: str,
        fallback_models: list[str] | None = None,
        temperature: float = 0.2,
    ):
        ...


@dataclass(slots=True)
class ReportInput:
    ticker: str
    market: str
    as_of_date: str
    model_alias: str | None = None
    output_path: str | None = None


@dataclass(slots=True)
class ReportOutput:
    markdown_path: str
    metadata_json: str
    warnings: list[str]


def _load_template(template_path: str) -> Template:
    path = Path(template_path)
    if not path.exists():
        raise FileNotFoundError(f"Missing template file: {path}")
    return Template(path.read_text(encoding="utf-8"))


def _build_default_output_path(output_dir: Path, ticker: str, market: str, as_of_date: str) -> Path:
    safe_ticker = ticker.upper().replace("/", "_")
    filename = f"{as_of_date}_{safe_ticker}_{market.upper()}_research.md"
    return output_dir / filename


def run_research_report(
    report_input: ReportInput,
    config: ResearchAgentConfig,
    data_source: DataSourceProtocol | None = None,
    llm_client: LLMClientProtocol | None = None,
) -> ReportOutput:
    warnings: list[str] = []
    market = report_input.market.upper()
    if market not in config.markets:
        raise ValueError(f"Unsupported market `{market}`. Allowed: {', '.join(config.markets)}")

    source = data_source or YahooFinanceDataSource()
    snapshot = source.fetch_snapshot(report_input.ticker, market)

    primary_model, model_candidates = resolve_model_candidates(
        report_input.model_alias or resolve_default_model(config),
        config,
    )
    fallback_models = [m for m in model_candidates if m != primary_model]

    client = llm_client or LiteLLMChatClient(
        base_url=config.litellm_base_url,
        api_key=os.getenv("LITELLM_MASTER_KEY", "dummy"),
        timeout_seconds=config.litellm_timeout_seconds,
    )
    llm_result = client.complete(
        system_prompt=build_system_prompt(),
        user_prompt=build_user_prompt(snapshot.as_prompt_dict()),
        primary_model=primary_model,
        fallback_models=fallback_models,
    )

    if llm_result.used_model != primary_model:
        warnings.append(
            f"Primary model `{primary_model}` failed, used fallback `{llm_result.used_model}`."
        )

    analysis_text = llm_result.content.strip()
    if STRICT_NON_ADVISORY_DISCLAIMER not in analysis_text:
        analysis_text += f"\n\n{STRICT_NON_ADVISORY_DISCLAIMER}"
        warnings.append("Disclaimer was appended automatically.")

    output_dir = resolve_output_dir(config)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = (
        Path(report_input.output_path)
        if report_input.output_path
        else _build_default_output_path(output_dir, report_input.ticker, market, report_input.as_of_date)
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)

    template = _load_template(config.template_path)
    rendered = template.render(
        ticker=report_input.ticker.upper(),
        market=market,
        as_of_date=report_input.as_of_date,
        model_used=llm_result.used_model,
        summary_snapshot_json=json.dumps(snapshot.as_prompt_dict(), indent=2),
        analysis_text=analysis_text,
    )
    output_path.write_text(rendered, encoding="utf-8")

    metadata = {
        "input": asdict(report_input),
        "used_model": llm_result.used_model,
        "model_attempts": llm_result.attempts,
        "generated_at": date.today().isoformat(),
        "snapshot": snapshot.as_prompt_dict(),
        "warnings": warnings,
    }
    metadata_path = output_path.with_suffix(".json")
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    return ReportOutput(
        markdown_path=str(output_path),
        metadata_json=str(metadata_path),
        warnings=warnings,
    )
