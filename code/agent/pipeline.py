"""Batch execution pipeline with atomic checkpointing, resume, and UTF-8 LF CSV export."""

from __future__ import annotations

import concurrent.futures
import csv
import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .config import AgentConfig
from .creative import CreativeInspector
from .data_layer import DataRepository
from .llm_client import LLMClient, UsageTracker
from .reasoning_agent import MarketingDecisionAgent


OUTPUT_COLUMNS = [
    "case_id",
    "allocations_json",
    "unallocated_budget_usd",
    "decision_metrics_json",
    "creative_recommendations_json",
    "comparisons_json",
    "evidence_refs_json",
    "rationale",
]


def _compact_json(val: Any) -> str:
    return json.dumps(val, ensure_ascii=False, separators=(",", ":"))


def _clean_number(val: Any) -> Any:
    if isinstance(val, (int, float)):
        if abs(float(val) - round(float(val))) < 1e-9:
            return int(round(float(val)))
        return round(float(val), 2)
    return val


def write_output_csv(
    out_path: Path,
    requests: List[Dict[str, Any]],
    results_by_case: Dict[str, Dict[str, Any]],
) -> None:
    """Write output CSV in exact request order using UTF-8 and LF line endings."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(OUTPUT_COLUMNS)
        for req in requests:
            cid = req["case_id"]
            if cid not in results_by_case:
                raise RuntimeError(f"Missing result for case_id '{cid}' when writing {out_path}")
            plan = results_by_case[cid]["plan"]
            writer.writerow(
                [
                    cid,
                    _compact_json(plan["allocations_json"]),
                    _clean_number(plan["unallocated_budget_usd"]),
                    _compact_json(plan["decision_metrics_json"]),
                    _compact_json(plan["creative_recommendations_json"]),
                    _compact_json(plan["comparisons_json"]),
                    _compact_json(plan["evidence_refs_json"]),
                    " ".join(str(plan["rationale"]).splitlines()).strip(),
                ]
            )
    tmp.replace(out_path)


def run_pipeline(
    config: AgentConfig,
    dataset_kind: str = "scored",
    output_path: Optional[Path] = None,
    workers: int = 4,
    resume: bool = True,
    limit: Optional[int] = None,
    case_ids: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """Run the AI marketing decision agent over sample or scored requests."""
    repo = DataRepository(config.dataset_dir)
    all_requests = repo.load_requests(dataset_kind=dataset_kind)

    selected = all_requests
    if case_ids:
        selected = [r for r in selected if r["case_id"] in case_ids]
    if limit is not None:
        selected = selected[:limit]

    trace_dir = config.traces_dir / dataset_kind
    trace_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = config.cache_dir / f"checkpoints_{dataset_kind}.jsonl"
    usage_path = config.cache_dir / f"usage_{dataset_kind}.json"

    tracker = UsageTracker(config)
    if resume and usage_path.exists():
        tracker.merge_from_file(usage_path)

    results_by_case: Dict[str, Dict[str, Any]] = {}
    if resume and ckpt_path.exists():
        with ckpt_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                    results_by_case[rec["case_id"]] = rec
                except Exception:
                    continue

    pending = [r for r in selected if r["case_id"] not in results_by_case]
    print(
        f"[pipeline] dataset={dataset_kind} total_selected={len(selected)} "
        f"resumed={len(selected)-len(pending)} to_run={len(pending)} workers={workers} "
        f"model={config.reasoning_model}",
        flush=True,
    )

    llm_client = LLMClient(config, tracker=tracker)
    creative_inspector = CreativeInspector(config, config.dataset_dir, llm_client=llm_client)
    agent = MarketingDecisionAgent(config, repo, llm_client, creative_inspector)

    ckpt_lock = threading.Lock()
    failures: List[Dict[str, str]] = []

    def _process(req: Dict[str, Any]) -> None:
        cid = req["case_id"]
        try:
            res = agent.run_case(req)
            trace_file = trace_dir / f"{cid}.json"
            trace_file.write_text(
                json.dumps(res["trace"], indent=2, ensure_ascii=False), encoding="utf-8"
            )
            ckpt_rec = {"case_id": cid, "plan": res["plan"]}
            with ckpt_lock:
                results_by_case[cid] = ckpt_rec
                with ckpt_path.open("a", encoding="utf-8") as cf:
                    cf.write(json.dumps(ckpt_rec, ensure_ascii=False) + "\n")
                tracker.save(usage_path)
            print(
                f"  [ok] {cid} ({req['campaign_id']}) | "
                f"allocs={len(res['plan']['allocations_json'])} "
                f"unalloc=${res['plan']['unallocated_budget_usd']} "
                f"calls={res['trace']['usage']['calls']} "
                f"tokens={res['trace']['usage']['total_tokens']} "
                f"dt={res['trace']['latency_sec']}s",
                flush=True,
            )
        except Exception as exc:
            with ckpt_lock:
                failures.append({"case_id": cid, "error": str(exc)})
                tracker.save(usage_path)
            print(f"  [FAIL] {cid}: {exc}", flush=True)

    if pending:
        if workers <= 1:
            for r in pending:
                _process(r)
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                futs = [pool.submit(_process, r) for r in pending]
                for fut in concurrent.futures.as_completed(futs):
                    fut.result()

    tracker.save(usage_path)

    default_out = (
        config.repo_root / "output.csv"
        if dataset_kind == "scored"
        else config.cache_dir / "sample_pred_output.csv"
    )
    target_out = output_path or default_out

    wrote_csv = False
    if not failures and all(r["case_id"] in results_by_case for r in selected):
        write_output_csv(target_out, selected, results_by_case)
        wrote_csv = True
        print(f"[pipeline] Wrote {len(selected)} rows to {target_out}", flush=True)
    else:
        print(
            f"[pipeline] Incomplete run: {len(failures)} failures; "
            f"resolved {sum(1 for r in selected if r['case_id'] in results_by_case)}/{len(selected)}.",
            flush=True,
        )

    repo.close_thread_conns()
    return {
        "dataset": dataset_kind,
        "selected": len(selected),
        "completed": sum(1 for r in selected if r["case_id"] in results_by_case),
        "failures": failures,
        "output_path": str(target_out) if wrote_csv else None,
        "usage": tracker.snapshot(),
    }
