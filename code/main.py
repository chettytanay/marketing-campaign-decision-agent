"""CLI entry point for the HackerRank Orchestrate December 2026 Marketing Decision Agent."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure code/ is importable when invoked as `python code/main.py` from repo root
CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from agent.config import AgentConfig
from agent.pipeline import run_pipeline


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the AI Marketing Decision Agent over scored or sample requests."
    )
    parser.add_argument(
        "--dataset",
        choices=["scored", "sample"],
        default="scored",
        help="Which request CSV to run (default: scored -> output.csv).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional custom output CSV path.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Parallel worker threads (default: 4).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional cap on number of cases to run.",
    )
    parser.add_argument(
        "--case-ids",
        type=str,
        default=None,
        help="Optional comma-separated list of case_ids to run.",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Ignore prior checkpoints and re-run selected cases.",
    )
    args = parser.parse_args()

    cfg = AgentConfig.from_env()
    case_set = (
        {c.strip() for c in args.case_ids.split(",") if c.strip()}
        if args.case_ids
        else None
    )
    summary = run_pipeline(
        config=cfg,
        dataset_kind=args.dataset,
        output_path=args.output,
        workers=max(1, args.workers),
        resume=not args.no_resume,
        limit=args.limit,
        case_ids=case_set,
    )
    return 0 if not summary["failures"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
