from __future__ import annotations

import os
from typing import Any


def build_autogen_litellm_config_list(model: str = "research_default") -> list[dict[str, Any]]:
    return [
        {
            "model": model,
            "api_key": os.getenv("LITELLM_MASTER_KEY", "dummy"),
            "base_url": os.getenv("LITELLM_BASE_URL", "http://127.0.0.1:4000/v1"),
            "api_type": "openai",
        }
    ]
