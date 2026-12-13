# Marketing Campaign Decision Agent

A temporal-aware decision agent for marketing budget allocation, A/B experiment evaluation, and creative selection across 500 campaign scenarios (built for the HackerRank Orchestrate December 2026 challenge). Given a campaign brief, SQLite performance and limit tables, creative media assets, and an `as_of` cutoff timestamp, the agent retrieves strictly pre-cutoff evidence, solves constrained budget allocations deterministically, and outputs verified JSON plans.

## Architecture & Repository Layout

```text
code/
├── main.py                      # CLI entry point to run sample or scored pipelines
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment configuration template
├── agent/
│   ├── config.py                # Env-driven runtime config (models, endpoints, retries, timeouts)
│   ├── data_layer.py            # SQLite & brief loader enforcing strict <= as_of filtering
│   ├── tools.py                 # Structured tool definitions exposed to the LLM loop
│   ├── llm_client.py            # OpenAI-compatible client (supports remote APIs & local vLLM)
│   ├── reasoning_agent.py       # Multi-turn tool-calling loop + pre-cutoff citation filter
│   ├── optimizer.py             # Deterministic solver for budget math, scope, and ad_limits
│   ├── experiments.py           # Evaluates analyzed A/B tests & formats new test proposals
│   ├── creative.py              # Multimodal image/video inspection with persistent disk cache
│   ├── verifier.py              # Inline plan auditor & targeted self-repair loop
│   └── pipeline.py              # Parallel batch runner with checkpoint resumption & trace export
├── evaluation/
│   ├── main.py                  # Independent evaluator auditing CSV rows and execution traces
│   ├── evaluation.md            # Per-case evaluator verdicts (500 scored cases)
│   └── usage_report.md          # Cumulative API call, token, and cost report
└── tests/
    └── test_agent_suite.py      # Unit and integration tests for cutoff, math, and schema rules
```

## How the System Works

### 1. Strict `as_of` Temporal Cutoff Enforcement
Every database query in `code/agent/data_layer.py` (`ab_tests.sqlite`, `ads.sqlite`, `ad_limits.sqlite`, `case_scopes.sqlite`, `delivery_report.sqlite`) filters records strictly at or before the request's `as_of` timestamp so future metrics or post-cutoff creatives cannot leak into decisions. Before finalizing any plan, `reasoning_agent.py` validates IDs via `get_valid_source_ids(case_id, campaign_id, as_of)` and strips any invalid or post-cutoff IDs from `evidence_refs_json` and `creative_recommendations_json`.

### 2. Hybrid LLM Reasoning + Deterministic Budget Optimizer
* **LLM Tool-Calling Loop (`reasoning_agent.py`):** Queries campaign briefs, delivery metrics, secondary KPIs, ad limits, and A/B test histories to identify eligible channels, markets, audiences, and creative assets.
* **Deterministic Optimizer (`optimizer.py`):** Computes exact `allocations_json` and `unallocated_budget_usd` values outside the LLM so total spend reconciles to the request budget, respects `ad_limits` caps, and protects secondary metric guardrails (`<=` / `>=` thresholds) without LLM arithmetic drift.

### 3. A/B Comparison & Experiment Logic (`experiments.py`)
* **Completed Tests (`status: "analyzed"`):** Extracts recorded `comparison_id` and arm IDs from `ab_tests.sqlite` (filtered by `as_of`) and reports both primary and secondary metrics per arm to guide reallocation.
* **New Test Proposals (`status: "proposed"`):** Sets `comparison_id: null` and evaluates `fits_deadline` whenever the campaign brief specifies a target decision date.

### 4. Multimodal Creative Inspection & Caching (`creative.py`)
Inspects image and video assets tied to eligible ads and persists descriptions to `vision_cache.json` so repeated media references across cases do not trigger redundant vision inference calls.

### 5. Inline Plan Verification & Self-Repair (`verifier.py`)
Each candidate output passes through `verify_plan` before acceptance. The verifier checks CSV/JSON schema structure, budget reconciliation, scope eligibility, secondary KPI thresholds, and `as_of` source validity—feeding specific error messages back into the model for targeted repair when a rule fails.

## Execution Setup (Google Colab + vLLM)

Generating all 500 scored plans without hitting commercial API rate limits or token quotas was executed across two checkpoint-resumed stages:
1. **Cases 1–245:** Run via an OpenAI-compatible endpoint (`muse-ember-1.1:free`) with incremental JSONL checkpointing (`code/cache/checkpoints_scored.jsonl`).
2. **Cases 246–500:** Self-hosted **`Qwen2.5-VL-7B-Instruct-AWQ`** on **Google Colab Pro (NVIDIA L4 GPU, 22.5 GB VRAM)** using **vLLM** (`--max-num-seqs 16 --max-model-len 24576 --enable-prefix-caching`) behind a local OpenAI-compatible server (`[http://127.0.0.1:8000/v1](http://127.0.0.1:8000/v1)`), syncing checkpoints, `vision_cache.json`, and `traces/scored/*.json` to Google Drive after every batch.

### Key Engineering Fixes Applied During Execution
* **`tool_choice` Forwarding (`code/agent/llm_client.py`):** Updated `LLMClient.chat_completion` and `_openai_compat_completion` to accept and forward optional `tool_choice` parameters cleanly to vLLM's OpenAI-compatible endpoint.
* **Context Window & Continuous Batching Tuning:** Raised vLLM `--max-model-len` to `24576` with `--enable-prefix-caching` and `--max-num-seqs 16` so multi-turn cases with long delivery and limit tables completed cleanly without context overflow.
* **Creative Citation Guard (`code/agent/reasoning_agent.py`):** Added pre-cutoff `get_valid_source_ids` filtering on `creative_recommendations_json` (matching `evidence_refs_json`) to eliminate post-cutoff media ID hallucinations on edge cases (`case_366`, `case_376`, `case_435`).

## Verified Results (500 Scored Cases)

Evaluated via `python code/evaluation/main.py --mode scored`:

| Metric | Result |
| :--- | :--- |
| **Scored Cases Completed** | `500 / 500` (`0` pipeline failures) |
| **Official Evaluator Verdicts** | `PASS = 434`, `WARN = 66`, `FAIL = 0` |
| **Local vLLM Run (`Qwen2.5-VL-7B-Instruct-AWQ`)** | `800` calls · `4,298,575` tokens (`3,941,518` prompt + `357,057` completion) |
| **Prior API Run (`muse-ember-1.1:free`)** | `1,633` calls · `10,452,944` tokens (`8,426,788` prompt + `2,026,156` completion) |
| **Cumulative Totals** | `2,433` calls · `14,751,519` tokens (`6,669,336` cached) · `$0.00` API cost |

## Setup & Reproduction

### 1. Install Dependencies
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r code/requirements.txt
```

### 2. Configure Environment
Copy `code/.env.example` to `code/.env` and point `OPENAI_BASE_URL` and `LLM_MODEL` to your OpenAI-compatible API or local vLLM server:
```env
LLM_PROVIDER=openai
OPENAI_BASE_URL=http://127.0.0.1:8000/v1
OPENAI_API_KEY=local-vllm
LLM_MODEL=campaign-agent
VISION_MODEL=campaign-agent
FAST_MODEL=campaign-agent
```

### 3. Generate `output.csv` & Run Evaluator
From the repository root (with `dataset/` present):
```bash
python code/main.py --dataset scored --workers 12 --resume
python code/evaluation/main.py --mode scored
```

## Evaluator Audit & Nondeterminism Notes
* **How the Evaluator Audits Decisions (`code/evaluation/main.py`):** Verifies the exact 8-column CSV schema and 500-row request ordering, confirms all cited `source_id`s exist at or before `as_of`, checks budget reconciliation (`sum(allocations) + unallocated_budget_usd == budget_usd`), validates channel/market/audience eligibility and `ad_limits`, verifies secondary metric thresholds, and cross-checks trace tool calls against final claims.
* **Reproducibility & Nondeterminism:** While `optimizer.py` and `verifier.py` are deterministic, LLM tool-call ordering and natural-language rationales can vary slightly across runs depending on inference temperature, vLLM continuous batching order, and model quantization. Checkpoints in `code/cache/checkpoints_scored.jsonl` and trace files in `code/traces/scored/` preserve the exact run that produced `output.csv`.
