# Marketing Campaign Decision Agent (`code/`)

Solution package for the HackerRank Orchestrate December 2026 challenge ("Are the Campaigns Working?"). Implements a temporal-aware, tool-using AI marketing decision agent, multimodal creative inspector, deterministic constraint optimizer, and independent evaluator across 500 scored campaign scenarios.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r code/requirements.txt
```

Copy `code/.env.example` to `code/.env` and configure your OpenAI-compatible endpoint or local vLLM server:

```env
LLM_PROVIDER=openai
OPENAI_BASE_URL=http://127.0.0.1:8000/v1
OPENAI_API_KEY=local-vllm
LLM_MODEL=campaign-agent
VISION_MODEL=campaign-agent
FAST_MODEL=campaign-agent
```

## Reproduce `output.csv` & Run Evaluator

Run from the repository root (with `dataset/` present):

```bash
python code/main.py --dataset scored --workers 12 --resume
python code/evaluation/main.py --mode scored
```

To run and evaluate the 37 worked sample cases:

```bash
python code/main.py --dataset sample --workers 4
python code/evaluation/main.py --mode sample
```

To run unit and adversarial tests:

```bash
pytest -v code/tests
```

## Colab + vLLM Reproduction Notes

All 500 scored plans were produced across two checkpoint-resumed stages:
1. **Cases 1–245:** Remote OpenAI-compatible endpoint (`muse-ember-1.1:free`) with incremental JSONL checkpointing (`code/cache/checkpoints_scored.jsonl`).
2. **Cases 246–500:** Self-hosted **`Qwen2.5-VL-7B-Instruct-AWQ`** on **Google Colab Pro (NVIDIA L4 GPU, 22.5 GB VRAM)** using **vLLM** (`--max-num-seqs 16 --max-model-len 24576 --enable-prefix-caching`) at `http://127.0.0.1:8000/v1`.

## Verified Results (500 Scored Cases)

Evaluated via `python code/evaluation/main.py --mode scored` (see `code/evaluation/evaluation.md` and `code/evaluation/usage_report.md`):
- **Scored Cases Completed:** `500 / 500` (`0` pipeline failures)
- **Official Evaluator Verdicts:** `PASS = 434`, `WARN = 66`, `FAIL = 0`
- **Local vLLM (`Qwen2.5-VL-7B-Instruct-AWQ`):** `800` calls · `4,298,575` tokens (`3,941,518` prompt + `357,057` completion)
- **Prior API (`muse-ember-1.1:free`):** `1,633` calls · `10,452,944` tokens (`8,426,788` prompt + `2,026,156` completion)
- **Cumulative Totals:** `2,433` calls · `14,751,519` tokens (`6,669,336` cached) · `$0.00` API cost

## How Comparisons, Evaluation & Nondeterminism Work

- **A/B Comparison Logic (`code/agent/experiments.py`):** Completed comparisons (`ab_tests.sqlite`, filtered by `reported_on <= as_of`) are reported with `status: "analyzed"`, recorded `comparison_id` and arm IDs, and pooled primary/secondary metrics per arm (with Fisher exact tests). Proposed tests set `status: "proposed"`, `comparison_id: null`, a `decision_rule`, and `fits_budget` / `fits_deadline` checks when test pricing or target dates are supplied.
- **Evaluator Audit (`code/evaluation/main.py`):** Verifies the exact 8-column CSV schema and 500-row request ordering, confirms all cited `source_id`s exist at or before `as_of`, checks budget reconciliation (`sum(allocations) + unallocated_budget_usd == budget_usd`), validates channel/market/audience eligibility and `ad_limits`, verifies secondary metric thresholds, and cross-checks trace tool calls against final claims.
- **Reproducibility & Nondeterminism:** `optimizer.py` and `verifier.py` are deterministic (`temperature=0.0` for inference), while LLM tool-call ordering and natural-language rationales may vary slightly across runs depending on inference temperature, vLLM continuous batching order, and model quantization. Checkpoints in `code/cache/checkpoints_scored.jsonl` and traces in `code/traces/scored/` preserve the exact run that produced `output.csv`.
