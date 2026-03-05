# FinRobot + Gemini (LiteLLM) Local Setup

This setup bootstraps a local research-report workflow on top of FinRobot with:
- Python `3.11.15` managed by `uv`
- Gemini routing via LiteLLM (`research_default` model alias)
- Multi-market report CLI (`US`, `HK`)
- Deterministic Markdown artifacts and smoke tests

## 1) Git bootstrap

Current repository was cloned from upstream.

If you have your own fork, point `origin` to it:

```bash
git remote set-url origin https://github.com/<your-user>/FinRobot.git
git remote -v
```

`upstream` should remain:
```bash
git remote add upstream https://github.com/AI4Finance-Foundation/FinRobot.git
```

## 2) Create environment and install

```bash
uv venv --python 3.11.15
uv sync --python 3.11 --extra dev
```

If `uv sync` is not preferred in your shell:
```bash
uv pip install -e .
uv pip install -r requirements-dev.txt
```

## 3) Configure environment variables

```bash
cp .env.example .env
```

Set these keys in `.env`:
- `GEMINI_API_KEY`
- `LITELLM_MASTER_KEY`
- `REPORT_DEFAULT_MODEL` (default `research_default`)
- `REPORT_OUTPUT_DIR` (default `artifacts/reports`)
- `LITELLM_BASE_URL` (default `http://127.0.0.1:4000/v1`)

## 4) Start LiteLLM

```bash
chmod +x scripts/start_litellm.sh
./scripts/start_litellm.sh
```

Primary routes are in [`config/litellm.yaml`](config/litellm.yaml):
- `research_default -> gemini/gemini-3-flash`
- fallback to `gemini/gemini-2.0-flash`
- fallback to `gemini/gemini-2.5-pro`

## 5) Run first report

In a second terminal:

```bash
uv run --python 3.11 python -m finrobot_research.cli run-report \
  --ticker NVDA \
  --market US
```

HK example:
```bash
uv run --python 3.11 python -m finrobot_research.cli run-report \
  --ticker 0700 \
  --market HK
```

Output files:
- Markdown: `artifacts/reports/<date>_<ticker>_<market>_research.md`
- Metadata JSON: matching `.json` path

## 6) Smoke validation

```bash
chmod +x scripts/smoke_setup.sh
./scripts/smoke_setup.sh
```

Optional LiteLLM health check:
```bash
CHECK_LITELLM=1 ./scripts/smoke_setup.sh
```

## 7) Autogen/FinRobot OpenAI config bridge

Use [`OAI_CONFIG_LIST_litellm`](OAI_CONFIG_LIST_litellm) for OpenAI-compatible calls through LiteLLM.
For FinRobot notebook flows that call `autogen.config_list_from_json`, point to this file.

## Troubleshooting

- `Missing GEMINI_API_KEY`:
  Add it to `.env` and restart shell/session.
- `LiteLLM 401/403`:
  Ensure `LITELLM_MASTER_KEY` matches the key used by the LiteLLM process.
- `Model not found`:
  Adjust model IDs in `config/litellm.yaml` to your currently enabled Gemini models.
- No data for ticker:
  Verify ticker suffix/format (`HK` uses `.HK`) and retry.
