"""Independent evaluation pipeline, baseline comparison, backtesting, and report generator."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

CODE_DIR = Path(__file__).resolve().parents[1]
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from agent.config import AgentConfig
from agent.data_layer import DataRepository
from agent.metrics import aggregate_scope_ad_metrics
from agent.optimizer import (
    baseline_equal_eligible,
    baseline_naive_ctr,
    optimize_allocations,
)
from agent.pipeline import OUTPUT_COLUMNS
from agent.verifier import verify_plan


CAUSAL_PHRASES = re.compile(
    r"\b(caused|proves?\s+that|definitely\s+drove|directly\s+caused)\b", re.IGNORECASE
)


def load_output_csv(path: Path, require_lf: bool = True) -> List[Dict[str, Any]]:
    raw_bytes = path.read_bytes()
    if require_lf and b"\r\n" in raw_bytes:
        raise ValueError(f"CRLF line endings detected in {path}; expected LF only.")
    _ = raw_bytes.decode("utf-8")
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != OUTPUT_COLUMNS:
            raise ValueError(
                f"CSV header mismatch in {path}: {reader.fieldnames} != {OUTPUT_COLUMNS}"
            )
        rows = list(reader)
    json_cols = [c for c in OUTPUT_COLUMNS if c.endswith("_json")]
    seen_ids = set()
    for r in rows:
        cid = r["case_id"]
        if cid in seen_ids:
            raise ValueError(f"Duplicate case_id '{cid}' in {path}")
        seen_ids.add(cid)
        for jc in json_cols:
            cell = r[jc]
            if "\n" in cell or "\r" in cell:
                raise ValueError(f"Multiline JSON in {cid}.{jc}")
            parsed = json.loads(cell)
            if not isinstance(parsed, list):
                raise ValueError(f"Cell {cid}.{jc} is not a JSON array.")
    return rows


def parse_row_plan(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "allocations_json": json.loads(row["allocations_json"]),
        "unallocated_budget_usd": float(row["unallocated_budget_usd"]),
        "decision_metrics_json": json.loads(row["decision_metrics_json"]),
        "creative_recommendations_json": json.loads(row["creative_recommendations_json"]),
        "comparisons_json": json.loads(row["comparisons_json"]),
        "evidence_refs_json": json.loads(row["evidence_refs_json"]),
        "rationale": row["rationale"],
    }


def evaluate_case(
    req: Dict[str, Any],
    row: Dict[str, Any],
    repo: DataRepository,
    trace_dir: Path,
) -> Dict[str, Any]:
    cid = req["case_id"]
    plan = parse_row_plan(row)
    vr = verify_plan(req, plan, repo)
    errors = list(vr.errors)
    warnings = list(vr.warnings)

    # Trace / Evidence Retrieval Review
    trace_path = trace_dir / f"{cid}.json"
    trace_ok = False
    tool_names: List[str] = []
    if trace_path.exists():
        trace = json.loads(trace_path.read_text(encoding="utf-8"))
        tool_names = [s["tool"] for s in trace.get("steps", []) if "tool" in s]
        trace_ok = "get_case_dossier" in tool_names
        if not trace_ok:
            errors.append("Trace missing get_case_dossier retrieval call.")
        # Check if A/B tests existed and were retrieved
        scopes = repo.get_case_scopes(cid)
        sids = [s["scope_id"] for s in scopes]
        delivs = repo.get_deliveries(sids, req["as_of"])
        dids = [d["delivery_id"] for d in delivs]
        ab_rows = repo.get_ab_tests(dids, req["as_of"])
        if ab_rows and "get_completed_ab_tests" not in tool_names:
            warnings.append("Completed A/B tests existed at cutoff but get_completed_ab_tests was not called.")
        vsegs = repo.get_video_segments(dids, req["as_of"])
        if vsegs and "get_video_segments" not in tool_names and "video" in req["question"].lower():
            warnings.append("Video segments existed for video question but get_video_segments was not called.")
    else:
        warnings.append("Trace file missing.")

    # Causal claim review
    has_analyzed_ab = any(c.get("status") == "analyzed" for c in plan["comparisons_json"])
    if CAUSAL_PHRASES.search(plan["rationale"]) and not has_analyzed_ab:
        warnings.append("Rationale uses strong causal phrasing without an analyzed A/B comparison.")

    # Question-specific test feasibility check
    q_low = req["question"].lower()
    if any(k in q_low for k in ["propose", "sketch", "future test", "a/b test"]) and not plan["comparisons_json"]:
        warnings.append("Question asks for a test proposal, but comparisons_json is empty.")

    evidence_ok = trace_ok and not any("evidence_refs_json" in e or "post-cutoff" in e for e in errors)
    reasoning_ok = not any(
        "decision_metrics_json" in e or "comparisons_json" in e or "creative_recommendations_json" in e
        for e in errors
    )
    decision_ok = not any(
        "allocations_json" in e or "Budget mismatch" in e or "INELIGIBLE" in e or "VIOLATES" in e or "exceeds" in e
        for e in errors
    )

    if errors:
        verdict = "FAIL"
    elif warnings:
        verdict = "PASS_WITH_WARNINGS"
    else:
        verdict = "PASS"

    return {
        "case_id": cid,
        "campaign_id": req["campaign_id"],
        "objective": req["objective"],
        "verdict": verdict,
        "evidence_ok": evidence_ok,
        "reasoning_ok": reasoning_ok,
        "decision_ok": decision_ok,
        "errors": errors,
        "warnings": warnings,
        "tools_used": tool_names,
        "alloc_count": len(plan["allocations_json"]),
        "unallocated_budget_usd": plan["unallocated_budget_usd"],
        "plan": plan,
    }


def evaluate_baseline_comparison(
    requests: List[Dict[str, Any]],
    eval_results: List[Dict[str, Any]],
    repo: DataRepository,
) -> Dict[str, Any]:
    """Compare Agent vs 3 baselines (Equal Eligible, Naive CTR, Conservative Greedy) at as_of."""
    strategies = {
        "AI Agent (Ours)": {"compliant_spend": 0.0, "total_spend": 0.0, "violating_cases": 0, "expected_outcomes": 0.0},
        "Baseline: Equal Eligible": {"compliant_spend": 0.0, "total_spend": 0.0, "violating_cases": 0, "expected_outcomes": 0.0},
        "Baseline: Naive CTR": {"compliant_spend": 0.0, "total_spend": 0.0, "violating_cases": 0, "expected_outcomes": 0.0},
        "Baseline: Conservative Greedy": {"compliant_spend": 0.0, "total_spend": 0.0, "violating_cases": 0, "expected_outcomes": 0.0},
    }
    res_by_cid = {r["case_id"]: r for r in eval_results}

    for req in requests:
        cid = req["case_id"]
        if cid not in res_by_cid:
            continue
        as_of = req["as_of"]
        scopes = repo.get_case_scopes(cid)
        sids = [s["scope_id"] for s in scopes]
        ads_by_id = {a["ad_id"]: a for a in repo.get_campaign_ads(req["campaign_id"], include_peer=True)}
        delivs = repo.get_deliveries(sids, as_of)
        dids = [d["delivery_id"] for d in delivs]
        outs = repo.get_outcome_reports(dids, as_of)
        secs = repo.get_secondary_reports(dids, as_of)
        lims = repo.get_ad_limits(sids, as_of)
        agg = aggregate_scope_ad_metrics(delivs, outs, secs, req)
        pair_map = {(m["ad_id"], m["scope_id"]): m for m in agg}

        plans = {
            "AI Agent (Ours)": res_by_cid[cid]["plan"]["allocations_json"],
            "Baseline: Equal Eligible": baseline_equal_eligible(
                req["budget_usd"], scopes, agg, ads_by_id, lims, as_of
            )["allocations"],
            "Baseline: Naive CTR": baseline_naive_ctr(
                req["budget_usd"], scopes, agg, ads_by_id, lims, as_of
            )["allocations"],
            "Baseline: Conservative Greedy": optimize_allocations(
                req["budget_usd"], req["objective"], scopes, agg, ads_by_id, lims, as_of
            )["allocations"],
        }

        for sname, allocs in plans.items():
            case_violated = False
            for a in allocs:
                aid = a["ad_variant_id"]
                sid = a["scope"]["scope_id"]
                amt = float(a["allocation_usd"])
                strategies[sname]["total_spend"] += amt
                m = pair_map.get((aid, sid))
                if m and m["secondary"].get("meets_limit") is True and m["primary"]["status"] == "confirmed":
                    strategies[sname]["compliant_spend"] += amt
                else:
                    case_violated = True
                if m and m["qualifying_outcomes"] and m["spend_usd"] > 0:
                    strategies[sname]["expected_outcomes"] += amt * (
                        float(m["qualifying_outcomes"]) / float(m["spend_usd"])
                    )
            if case_violated:
                strategies[sname]["violating_cases"] += 1

    n_cases = max(1, len(res_by_cid))
    summary = {}
    for sname, d in strategies.items():
        tot = d["total_spend"]
        comp_pct = round(100.0 * d["compliant_spend"] / tot, 2) if tot > 0 else 100.0
        summary[sname] = {
            "total_allocated_usd": round(tot, 2),
            "compliant_spend_pct": comp_pct,
            "cases_with_constraint_violation": d["violating_cases"],
            "constraint_safe_case_pct": round(100.0 * (n_cases - d["violating_cases"]) / n_cases, 2),
            "projected_outcomes_per_100_usd": round(100.0 * d["expected_outcomes"] / tot, 2)
            if tot > 0
            else 0.0,
        }
    return summary


def compare_against_sample_reference(
    eval_results: List[Dict[str, Any]], sample_out_path: Path
) -> Dict[str, Any]:
    ref_rows = {r["case_id"]: parse_row_plan(r) for r in load_output_csv(sample_out_path, require_lf=False)}
    n = 0
    exact_pair_set = 0
    exact_alloc_dollars = 0
    exact_unalloc = 0
    creative_presence_match = 0
    comp_presence_match = 0
    l1_errors: List[float] = []
    discrepancies: List[Dict[str, Any]] = []

    for er in eval_results:
        cid = er["case_id"]
        if cid not in ref_rows:
            continue
        n += 1
        pred = er["plan"]
        ref = ref_rows[cid]
        p_map = {(a["ad_variant_id"], a["scope"]["scope_id"]): float(a["allocation_usd"]) for a in pred["allocations_json"]}
        r_map = {(a["ad_variant_id"], a["scope"]["scope_id"]): float(a["allocation_usd"]) for a in ref["allocations_json"]}
        if set(p_map.keys()) == set(r_map.keys()):
            exact_pair_set += 1
        if p_map == r_map:
            exact_alloc_dollars += 1
        else:
            all_k = set(p_map.keys()) | set(r_map.keys())
            l1 = sum(abs(p_map.get(k, 0.0) - r_map.get(k, 0.0)) for k in all_k)
            l1_errors.append(l1)
            discrepancies.append(
                {
                    "case_id": cid,
                    "pred_allocs": p_map,
                    "ref_allocs": r_map,
                    "pred_unalloc": pred["unallocated_budget_usd"],
                    "ref_unalloc": ref["unallocated_budget_usd"],
                }
            )
        if abs(float(pred["unallocated_budget_usd"]) - float(ref["unallocated_budget_usd"])) <= 0.01:
            exact_unalloc += 1
        if bool(pred["creative_recommendations_json"]) == bool(ref["creative_recommendations_json"]):
            creative_presence_match += 1
        if bool(pred["comparisons_json"]) == bool(ref["comparisons_json"]):
            comp_presence_match += 1

    return {
        "n": n,
        "exact_pair_set_match": exact_pair_set,
        "exact_alloc_dollars_match": exact_alloc_dollars,
        "exact_unallocated_match": exact_unalloc,
        "creative_presence_match": creative_presence_match,
        "comparison_presence_match": comp_presence_match,
        "mean_alloc_l1_on_mismatch": round(sum(l1_errors) / len(l1_errors), 2) if l1_errors else 0.0,
        "discrepancies": discrepancies,
    }


def write_evaluation_report(
    out_path: Path,
    mode: str,
    eval_results: List[Dict[str, Any]],
    baseline_summary: Dict[str, Any],
    sample_cmp: Optional[Dict[str, Any]],
) -> None:
    counts = Counter(r["verdict"] for r in eval_results)
    n = len(eval_results)
    ev_ok = sum(1 for r in eval_results if r["evidence_ok"])
    rs_ok = sum(1 for r in eval_results if r["reasoning_ok"])
    dc_ok = sum(1 for r in eval_results if r["decision_ok"])

    lines: List[str] = [
        f"# Independent Evaluation Report ({mode.upper()} Run)",
        "",
        "## Aggregate Scorecard",
        "",
        f"- **Cases Evaluated:** {n}",
        f"- **PASS:** {counts['PASS']} ({round(100*counts['PASS']/max(1,n), 2)}%)",
        f"- **PASS_WITH_WARNINGS:** {counts['PASS_WITH_WARNINGS']} ({round(100*counts['PASS_WITH_WARNINGS']/max(1,n), 2)}%)",
        f"- **FAIL:** {counts['FAIL']} ({round(100*counts['FAIL']/max(1,n), 2)}%)",
        f"- **Evidence Retrieval & Cutoff Pass:** {ev_ok}/{n}",
        f"- **Reasoning & Metric Consistency Pass:** {rs_ok}/{n}",
        f"- **Decision & Constraint Compliance Pass:** {dc_ok}/{n}",
        "",
        "## Baseline & Historical Cutoff Comparison",
        "",
        "| Strategy | Total Allocated (USD) | Compliant Spend % | Constraint-Safe Cases % | Projected Outcomes / $100 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for sname, stats_d in baseline_summary.items():
        lines.append(
            f"| {sname} | {stats_d['total_allocated_usd']} | {stats_d['compliant_spend_pct']}% | "
            f"{stats_d['constraint_safe_case_pct']}% | {stats_d['projected_outcomes_per_100_usd']} |"
        )

    if sample_cmp is not None:
        sn = max(1, sample_cmp["n"])
        lines.extend(
            [
                "",
                "## Sample Worked-Plan Reference Comparison (`sample_output.csv`)",
                "",
                f"- **Matched Pair Set:** {sample_cmp['exact_pair_set_match']}/{sn} ({round(100*sample_cmp['exact_pair_set_match']/sn, 1)}%)",
                f"- **Exact Dollar Allocations:** {sample_cmp['exact_alloc_dollars_match']}/{sn} ({round(100*sample_cmp['exact_alloc_dollars_match']/sn, 1)}%)",
                f"- **Exact Unallocated Budget:** {sample_cmp['exact_unallocated_match']}/{sn} ({round(100*sample_cmp['exact_unallocated_match']/sn, 1)}%)",
                f"- **Creative Rec Presence Match:** {sample_cmp['creative_presence_match']}/{sn}",
                f"- **Comparison Presence Match:** {sample_cmp['comparison_presence_match']}/{sn}",
            ]
        )
        if sample_cmp["discrepancies"]:
            lines.extend(["", "### Sample Allocation Discrepancies", ""])
            for d in sample_cmp["discrepancies"]:
                lines.append(
                    f"- `{d['case_id']}`: pred={d['pred_allocs']} (unalloc={d['pred_unalloc']}) "
                    f"vs ref={d['ref_allocs']} (unalloc={d['ref_unalloc']})"
                )

    lines.extend(
        [
            "",
            "## Per-Case Evaluation Verdicts",
            "",
            "| case_id | campaign_id | objective | verdict | evidence | reasoning | decision | tools_used | notes |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for r in eval_results:
        notes_list = r["errors"] + r["warnings"]
        notes = "; ".join(notes_list).replace("|", "/") if notes_list else "All checks passed."
        tools_str = ", ".join(dict.fromkeys(r["tools_used"])) if r["tools_used"] else "none"
        lines.append(
            f"| {r['case_id']} | {r['campaign_id']} | {r['objective']} | **{r['verdict']}** | "
            f"{'PASS' if r['evidence_ok'] else 'FAIL'} | {'PASS' if r['reasoning_ok'] else 'FAIL'} | "
            f"{'PASS' if r['decision_ok'] else 'FAIL'} | {tools_str} | {notes} |"
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_usage_report(out_path: Path, mode: str, usage_path: Path, n_requests: int) -> None:
    if usage_path.exists():
        data = json.loads(usage_path.read_text(encoding="utf-8"))
    else:
        data = {"models": [], "totals": {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "cached_tokens": 0, "estimated_cost_usd": 0.0, "errors": 0}}

    totals = data["totals"]
    n = max(1, n_requests)
    avg_tokens = round(totals["total_tokens"] / n, 2)
    avg_cost = round(totals["estimated_cost_usd"] / n, 6)

    lines = [
        f"# Token Usage and Cost Report ({mode.upper()} Run)",
        "",
        f"- **Requests in Run:** {n_requests}",
        f"- **Total Model Calls:** {totals['calls']}",
        f"- **Total Input (Prompt) Tokens:** {totals['prompt_tokens']:,}",
        f"- **Total Output (Completion) Tokens:** {totals['completion_tokens']:,}",
        f"- **Total Tokens:** {totals['total_tokens']:,}",
        f"- **Cached Input Tokens:** {totals.get('cached_tokens', 0):,}",
        f"- **Average Tokens per Request:** {avg_tokens:,}",
        f"- **Estimated Total Cost (USD):** ${totals['estimated_cost_usd']:.6f}",
        f"- **Estimated Cost per Request (USD):** ${avg_cost:.6f}",
        f"- **API Errors Logged:** {totals.get('errors', 0)}",
        "",
        "## Per-Model Breakdown",
        "",
        "| Provider | Model | Calls | Input Tokens | Output Tokens | Total Tokens | Cached Tokens | Estimated Cost (USD) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for m in data.get("models", []):
        lines.append(
            f"| {m['provider']} | `{m['model']}` | {m['calls']} | {m['prompt_tokens']:,} | "
            f"{m['completion_tokens']:,} | {m['total_tokens']:,} | {m.get('cached_tokens', 0):,} | "
            f"${m['estimated_cost_usd']:.6f} |"
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate agent output CSV and traces.")
    parser.add_argument("--mode", choices=["scored", "sample"], default="scored")
    parser.add_argument("--csv", type=Path, default=None)
    args = parser.parse_args()

    cfg = AgentConfig.from_env()
    repo = DataRepository(cfg.dataset_dir)
    requests = repo.load_requests(dataset_kind=args.mode)
    csv_path = args.csv or (
        cfg.repo_root / "output.csv"
        if args.mode == "scored"
        else cfg.cache_dir / "sample_pred_output.csv"
    )
    rows = load_output_csv(csv_path)
    row_map = {r["case_id"]: r for r in rows}

    if len(rows) != len(requests):
        raise RuntimeError(f"Row count mismatch: {len(rows)} rows vs {len(requests)} requests.")
    if set(row_map.keys()) != {r["case_id"] for r in requests}:
        raise RuntimeError("Case ID set mismatch between output CSV and requests CSV.")

    trace_dir = cfg.traces_dir / args.mode
    eval_results = [evaluate_case(req, row_map[req["case_id"]], repo, trace_dir) for req in requests]
    baseline_summary = evaluate_baseline_comparison(requests, eval_results, repo)
    sample_cmp = (
        compare_against_sample_reference(eval_results, cfg.dataset_dir / "sample_output.csv")
        if args.mode == "sample"
        else None
    )

    eval_md = cfg.evaluation_dir / "evaluation.md"
    usage_md = cfg.evaluation_dir / "usage_report.md"
    usage_json = cfg.cache_dir / f"usage_{args.mode}.json"

    write_evaluation_report(eval_md, args.mode, eval_results, baseline_summary, sample_cmp)
    write_usage_report(usage_md, args.mode, usage_json, len(requests))

    fails = sum(1 for r in eval_results if r["verdict"] == "FAIL")
    warns = sum(1 for r in eval_results if r["verdict"] == "PASS_WITH_WARNINGS")
    passes = sum(1 for r in eval_results if r["verdict"] == "PASS")
    print(f"[eval] mode={args.mode} total={len(eval_results)} PASS={passes} WARN={warns} FAIL={fails}")
    if sample_cmp:
        print(
            f"[eval-sample] pair_set={sample_cmp['exact_pair_set_match']}/{sample_cmp['n']} "
            f"exact_dollars={sample_cmp['exact_alloc_dollars_match']}/{sample_cmp['n']} "
            f"unalloc={sample_cmp['exact_unallocated_match']}/{sample_cmp['n']}"
        )
    repo.close_thread_conns()
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
