from __future__ import annotations

import json
from typing import Any

from .config import STRICT_NON_ADVISORY_DISCLAIMER


def build_system_prompt() -> str:
    return (
        "You are a financial research analyst generating evidence-based equity research notes. "
        "Do not provide direct buy or sell instructions. "
        "Always keep uncertainty explicit and avoid fabricated numbers."
    )


def build_user_prompt(snapshot: dict[str, Any]) -> str:
    payload = json.dumps(snapshot, indent=2, ensure_ascii=False)
    return (
        "Use the market snapshot below to produce a concise research report with sections:\n"
        "1) Company Overview\n"
        "2) Key Bullish Catalysts\n"
        "3) Key Bearish Risks\n"
        "4) Valuation Context\n"
        "5) Near-Term Monitoring Checklist\n"
        "Keep each section factual and source-aware. If data is missing, state it clearly.\n\n"
        "Snapshot JSON:\n"
        f"{payload}\n\n"
        f"Append this exact disclaimer at the end:\n{STRICT_NON_ADVISORY_DISCLAIMER}"
    )
