#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[smoke] Verifying uv and Python runtime..."
uv --version
uv run --python 3.11 python -V

echo "[smoke] Import checks..."
PYTHONWARNINGS=ignore uv run --python 3.11 python - <<'PY'
import finrobot
import finrobot_research
print("finrobot import ok")
print("finrobot_research import ok")
PY

if [[ "${CHECK_LITELLM:-0}" == "1" ]]; then
  echo "[smoke] Checking LiteLLM endpoint..."
  PYTHONWARNINGS=ignore uv run --python 3.11 python - <<'PY'
import os
import requests

url = os.getenv("LITELLM_BASE_URL", "http://127.0.0.1:4000/v1")
health = url.replace("/v1", "/health")
r = requests.get(health, timeout=5)
r.raise_for_status()
print("LiteLLM health check ok:", health)
PY
fi

echo "[smoke] Running pytest..."
PYTHONWARNINGS=ignore uv run --python 3.11 pytest -q tests

echo "[smoke] Complete."
