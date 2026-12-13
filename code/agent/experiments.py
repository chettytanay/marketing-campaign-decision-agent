"""Completed A/B test analysis and proposed A/B test feasibility engine."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from scipy import stats  # type: ignore

from .metrics import check_secondary_limit, compute_delivery_record_metrics, _compute_primary_metric


def analyze_ab_tests(
    ab_rows: List[Dict[str, Any]],
    deliveries_by_id: Dict[str, Dict[str, Any]],
    outcome_rows: List[Dict[str, Any]],
    secondary_rows: List[Dict[str, Any]],
    request: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Group ab_tests by comparison_id and arm_id, compute arm metrics and statistical checks."""
    by_comp: Dict[str, Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for row in ab_rows:
        by_comp[row["comparison_id"]][row["arm_id"]].append(row)

    results: List[Dict[str, Any]] = []
    for comp_id, arms_map in sorted(by_comp.items()):
        arm_summaries: List[Dict[str, Any]] = []
        for arm_id, rows in sorted(arms_map.items()):
            deliv_ids = [r["delivery_id"] for r in rows]
            arm_delivs = [deliveries_by_id[did] for did in deliv_ids if did in deliveries_by_id]
            ad_ids = sorted({d["ad_id"] for d in arm_delivs})
            scope_ids = sorted({d["scope_id"] for d in arm_delivs})

            per_deliv_metrics = [
                compute_delivery_record_metrics(d, outcome_rows, secondary_rows, request)
                for d in arm_delivs
            ]
            total_spend = round(sum(m["spend_usd"] for m in per_deliv_metrics), 2)
            total_impr = sum(m["impressions"] for m in per_deliv_metrics)
            total_clicks = sum(m["clicks"] for m in per_deliv_metrics)

            if per_deliv_metrics and all(
                m["primary"]["status"] == "confirmed" for m in per_deliv_metrics
            ):
                total_outcomes = sum(int(m["qualifying_outcomes"]) for m in per_deliv_metrics)
                primary_info = _compute_primary_metric(
                    objective=request["objective"],
                    spend_usd=total_spend,
                    qualifying_outcomes=total_outcomes,
                    unit_value=request.get("outcome_value_usd"),
                    incentive_cost=request.get("incentive_cost_usd") or 0.0,
                )
            else:
                total_outcomes = None
                st = (
                    "pending"
                    if any(m["primary"]["status"] == "pending" for m in per_deliv_metrics)
                    else "unavailable"
                )
                primary_info = {
                    "name": request["objective"],
                    "value": None,
                    "status": st,
                }

            if per_deliv_metrics and all(
                m["secondary"]["status"] == "confirmed" for m in per_deliv_metrics
            ):
                sec_num = sum(int(m["secondary"]["numerator"]) for m in per_deliv_metrics)
                sec_den = sum(int(m["secondary"]["denominator"]) for m in per_deliv_metrics)
                sec_rate = round(100.0 * sec_num / sec_den, 2) if sec_den > 0 else None
                sec_meets = (
                    check_secondary_limit(
                        sec_num,
                        sec_den,
                        request["secondary_operator"],
                        request["secondary_limit_pct"],
                    )
                    if sec_den > 0
                    else None
                )
            else:
                sec_num, sec_den, sec_rate, sec_meets = None, None, None, None

            arm_summaries.append(
                {
                    "arm_id": arm_id,
                    "ad_ids": ad_ids,
                    "scope_ids": scope_ids,
                    "delivery_ids": deliv_ids,
                    "spend_usd": total_spend,
                    "impressions": total_impr,
                    "clicks": total_clicks,
                    "qualifying_outcomes": total_outcomes,
                    "primary": primary_info,
                    "secondary_numerator": sec_num,
                    "secondary_denominator": sec_den,
                    "secondary_rate_pct": sec_rate,
                    "secondary_meets_limit": sec_meets,
                    "assignment_method": rows[0]["assignment_method"],
                    "changed_element": rows[0]["changed_element"],
                    "held_fixed": rows[0]["held_fixed"],
                    "reported_on": rows[0]["reported_on"],
                }
            )

        stat_note = None
        if len(arm_summaries) == 2:
            a, b = arm_summaries[0], arm_summaries[1]
            if (
                a["secondary_numerator"] is not None
                and b["secondary_numerator"] is not None
                and a["secondary_denominator"]
                and b["secondary_denominator"]
            ):
                table = [
                    [a["secondary_numerator"], a["secondary_denominator"] - a["secondary_numerator"]],
                    [b["secondary_numerator"], b["secondary_denominator"] - b["secondary_numerator"]],
                ]
                _, p_sec = stats.fisher_exact(table)
                stat_note = f"Secondary rate Fisher exact p={p_sec:.4f}"
            if (
                a["qualifying_outcomes"] is not None
                and b["qualifying_outcomes"] is not None
                and a["clicks"] > 0
                and b["clicks"] > 0
                and a["qualifying_outcomes"] <= a["clicks"]
                and b["qualifying_outcomes"] <= b["clicks"]
            ):
                table_o = [
                    [a["qualifying_outcomes"], a["clicks"] - a["qualifying_outcomes"]],
                    [b["qualifying_outcomes"], b["clicks"] - b["qualifying_outcomes"]],
                ]
                _, p_out = stats.fisher_exact(table_o)
                out_note = f"Outcome/click Fisher exact p={p_out:.4f}"
                stat_note = f"{stat_note}; {out_note}" if stat_note else out_note

        results.append(
            {
                "comparison_id": comp_id,
                "reported_on": max(a["reported_on"] for a in arm_summaries),
                "arms": arm_summaries,
                "statistical_note": stat_note,
            }
        )
    return results


def evaluate_test_feasibility(
    available_budget_usd: float,
    arm_a_cost_usd: float,
    arm_b_cost_usd: float,
    one_time_fee_usd: float = 0.0,
    start_date: Optional[str] = None,
    delivery_days: Optional[int] = None,
    reporting_window_days: Optional[int] = None,
    target_use_date: Optional[str] = None,
    min_per_arm_usd: Optional[float] = None,
) -> Dict[str, Any]:
    """Compute exact cost, shortfall, per-arm affordability, and timeline feasibility."""
    est_cost = round(float(arm_a_cost_usd) + float(arm_b_cost_usd) + float(one_time_fee_usd), 2)
    avail = round(float(available_budget_usd), 2)
    fits_budget = avail + 1e-9 >= est_cost
    shortfall = round(max(0.0, est_cost - avail), 2)
    remaining_after_fees = max(0.0, avail - float(one_time_fee_usd))
    affordable_per_arm = round(remaining_after_fees / 2.0, 2)

    out: Dict[str, Any] = {
        "estimated_cost_usd": est_cost,
        "available_for_test_usd": avail,
        "fits_budget": fits_budget,
        "shortfall_usd": shortfall,
        "affordable_per_arm_usd": affordable_per_arm,
    }
    if min_per_arm_usd is not None:
        out["min_per_arm_usd"] = float(min_per_arm_usd)
        out["per_arm_shortfall_usd"] = round(max(0.0, float(min_per_arm_usd) - affordable_per_arm), 2)

    if start_date and delivery_days is not None and reporting_window_days is not None and target_use_date:
        d0 = datetime.strptime(start_date, "%Y-%m-%d").date()
        dt = datetime.strptime(target_use_date, "%Y-%m-%d").date()
        total_days = int(delivery_days) + int(reporting_window_days)
        avail_days = (dt - d0).days
        out["total_days_needed"] = total_days
        out["days_until_target"] = avail_days
        out["fits_deadline"] = avail_days >= total_days
    return out
