"""Deterministic metric calculations, uncertainty intervals, and scenario math."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple


def wilson_ci(successes: int, total: int, z: float = 1.96) -> Optional[Tuple[float, float]]:
    """Compute 95% Wilson score confidence interval (as percentages 0..100)."""
    if total <= 0:
        return None
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    lo = max(0.0, (center - half) * 100.0)
    hi = min(100.0, (center + half) * 100.0)
    return (round(lo, 2), round(hi, 2))


def check_secondary_limit(
    numerator: int,
    denominator: int,
    operator: str,
    limit_pct: float,
) -> Optional[bool]:
    """Check secondary metric against limit using exact rational comparison."""
    if denominator <= 0:
        return None
    rate_pct = (100.0 * numerator) / denominator
    eps = 1e-9
    if operator == "<=":
        return rate_pct <= limit_pct + eps
    if operator == "<":
        return rate_pct < limit_pct - eps
    if operator == ">=":
        return rate_pct >= limit_pct - eps
    if operator == ">":
        return rate_pct > limit_pct + eps
    raise ValueError(f"Unsupported secondary operator: {operator}")


def max_tolerable_numerator(denominator: int, operator: str, limit_pct: float) -> Optional[int]:
    """Return boundary integer count that still satisfies <= or >= limit_pct."""
    if denominator <= 0:
        return None
    if operator == "<=":
        return int(math.floor((denominator * limit_pct) / 100.0 + 1e-9))
    if operator == "<":
        val = (denominator * limit_pct) / 100.0
        return int(math.ceil(val - 1.0 - 1e-9))
    if operator == ">=":
        return int(math.ceil((denominator * limit_pct) / 100.0 - 1e-9))
    if operator == ">":
        val = (denominator * limit_pct) / 100.0
        return int(math.floor(val + 1.0 + 1e-9))
    return None


def latest_by_key(
    rows: List[Dict[str, Any]], key_fields: Tuple[str, ...]
) -> Dict[Tuple[Any, ...], Dict[str, Any]]:
    """Keep the most recent snapshot (reported_on <= as_of already filtered) per key."""
    latest: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
    for r in rows:
        k = tuple(r[f] for f in key_fields)
        prev = latest.get(k)
        if prev is None or (r["reported_on"], r.get("report_id", "")) >= (
            prev["reported_on"],
            prev.get("report_id", ""),
        ):
            latest[k] = r
    return latest


def compute_delivery_record_metrics(
    delivery: Dict[str, Any],
    outcome_rows: List[Dict[str, Any]],
    secondary_rows: List[Dict[str, Any]],
    request: Dict[str, Any],
    unit_value_override: Optional[float] = None,
    incentive_override: Optional[float] = None,
) -> Dict[str, Any]:
    """Compute metrics for a single delivery record strictly from cutoff-filtered rows."""
    did = delivery["delivery_id"]
    spend = float(delivery["spend_usd"])
    impr = int(delivery["impressions"])
    clicks = int(delivery["clicks"])
    interactions = delivery.get("interactions")
    vid_starts = delivery.get("video_starts")

    ctr_pct = round(100.0 * clicks / impr, 2) if impr > 0 else None
    cpc_usd = round(spend / clicks, 2) if clicks > 0 else None
    cpm_usd = round(1000.0 * spend / impr, 2) if impr > 0 else None

    latest_out = latest_by_key(
        [o for o in outcome_rows if o["delivery_id"] == did], ("event",)
    )
    funnel_events: Dict[str, Any] = {}
    decoy_notes: List[str] = []
    for (ev,), row in latest_out.items():
        if row["stage"] == "funnel":
            if ev == "dashboard_display_count":
                decoy_notes.append(
                    f"{row['report_id']}: dashboard_display_count={row['count']} ({row.get('measurement_definition')})"
                )
            else:
                funnel_events[ev] = {
                    "count": row["count"],
                    "report_id": row["report_id"],
                    "reported_on": row["reported_on"],
                    "definition": row.get("measurement_definition"),
                }

    target_ev = request["success_event"]
    out_row = latest_out.get((target_ev,))
    primary_info: Dict[str, Any]
    qual_outcomes: Optional[int] = None
    out_report_id: Optional[str] = None
    out_settles_on: Optional[str] = None
    out_def: Optional[str] = None

    if out_row is None:
        primary_info = {
            "name": request["objective"],
            "value": None,
            "unit": _objective_unit(request["objective"]),
            "status": "unavailable",
        }
    else:
        out_report_id = out_row["report_id"]
        out_settles_on = out_row.get("settles_on")
        out_def = out_row.get("measurement_definition")
        if out_row["count"] is None:
            status = "pending" if out_settles_on else "unavailable"
            primary_info = {
                "name": request["objective"],
                "value": None,
                "unit": _objective_unit(request["objective"]),
                "status": status,
            }
        else:
            qual_outcomes = int(out_row["count"])
            primary_info = _compute_primary_metric(
                objective=request["objective"],
                spend_usd=spend,
                qualifying_outcomes=qual_outcomes,
                unit_value=unit_value_override
                if unit_value_override is not None
                else request.get("outcome_value_usd"),
                incentive_cost=incentive_override
                if incentive_override is not None
                else (request.get("incentive_cost_usd") or 0.0),
            )

    latest_sec = latest_by_key(
        [s for s in secondary_rows if s["delivery_id"] == did], ("metric",)
    )
    sec_name = request["secondary_metric"]
    sec_row = latest_sec.get((sec_name,))
    sec_report_id: Optional[str] = None
    sec_settles_on: Optional[str] = None
    sec_window_days: Optional[int] = None
    sec_num: Optional[int] = None
    sec_den: Optional[int] = None

    if sec_row is None:
        secondary_info = {
            "name": sec_name,
            "value": None,
            "unit": "percent",
            "status": "unavailable",
            "operator": request["secondary_operator"],
            "limit": request["secondary_limit_pct"],
            "meets_limit": None,
        }
    else:
        sec_report_id = sec_row["report_id"]
        sec_settles_on = sec_row.get("settles_on")
        sec_window_days = sec_row.get("window_days")
        sec_num = sec_row["numerator"]
        sec_den = sec_row["denominator"]
        if sec_num is None or sec_den is None:
            status = "pending" if sec_settles_on else "unavailable"
            secondary_info = {
                "name": sec_name,
                "value": None,
                "unit": "percent",
                "status": status,
                "operator": request["secondary_operator"],
                "limit": request["secondary_limit_pct"],
                "meets_limit": None,
            }
        elif sec_den == 0:
            secondary_info = {
                "name": sec_name,
                "value": None,
                "unit": "percent",
                "status": "unavailable",
                "operator": request["secondary_operator"],
                "limit": request["secondary_limit_pct"],
                "meets_limit": None,
                "numerator": 0,
                "denominator": 0,
            }
        else:
            rate_pct = round(100.0 * sec_num / sec_den, 2)
            meets = check_secondary_limit(
                sec_num,
                sec_den,
                request["secondary_operator"],
                request["secondary_limit_pct"],
            )
            secondary_info = {
                "name": sec_name,
                "value": rate_pct,
                "unit": "percent",
                "status": "confirmed",
                "operator": request["secondary_operator"],
                "limit": request["secondary_limit_pct"],
                "meets_limit": meets,
                "numerator": int(sec_num),
                "denominator": int(sec_den),
            }

    return {
        "delivery_id": did,
        "scope_id": delivery["scope_id"],
        "ad_id": delivery["ad_id"],
        "delivery_date": delivery["delivery_date"],
        "impressions": impr,
        "clicks": clicks,
        "interactions": interactions,
        "video_starts": vid_starts,
        "spend_usd": round(spend, 2),
        "ctr_pct": ctr_pct,
        "cpc_usd": cpc_usd,
        "cpm_usd": cpm_usd,
        "qualifying_outcomes": qual_outcomes,
        "primary": primary_info,
        "secondary": secondary_info,
        "funnel_events": funnel_events,
        "decoy_notes": decoy_notes,
        "outcome_report_id": out_report_id,
        "outcome_settles_on": out_settles_on,
        "outcome_definition": out_def,
        "secondary_report_id": sec_report_id,
        "secondary_settles_on": sec_settles_on,
        "secondary_window_days": sec_window_days,
        "secondary_ci_95": wilson_ci(int(sec_num), int(sec_den))
        if sec_num is not None and sec_den
        else None,
        "max_tolerable_numerator": max_tolerable_numerator(
            int(sec_den), request["secondary_operator"], request["secondary_limit_pct"]
        )
        if sec_den
        else None,
    }


def aggregate_scope_ad_metrics(
    deliveries: List[Dict[str, Any]],
    outcome_rows: List[Dict[str, Any]],
    secondary_rows: List[Dict[str, Any]],
    request: Dict[str, Any],
    unit_value_override: Optional[float] = None,
    incentive_override: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """Aggregate delivery metrics per (ad_id, scope_id) pair, pooling multiple deliveries cleanly."""
    per_deliv = [
        compute_delivery_record_metrics(
            d,
            outcome_rows,
            secondary_rows,
            request,
            unit_value_override=unit_value_override,
            incentive_override=incentive_override,
        )
        for d in deliveries
    ]
    grouped: Dict[Tuple[str, str], List[Dict[str, Any]]] = defaultdict(list)
    for rec in per_deliv:
        grouped[(rec["ad_id"], rec["scope_id"])].append(rec)

    aggregated: List[Dict[str, Any]] = []
    for (ad_id, scope_id), recs in grouped.items():
        if len(recs) == 1:
            r = dict(recs[0])
            r["delivery_ids"] = [r["delivery_id"]]
            r["outcome_report_ids"] = [r["outcome_report_id"]] if r["outcome_report_id"] else []
            r["secondary_report_ids"] = [r["secondary_report_id"]] if r["secondary_report_id"] else []
            r["pooled_deliveries"] = 1
            r["uncertainty_flags"] = _build_uncertainty_flags(r)
            aggregated.append(r)
            continue

        # Pool multiple deliveries for the same (ad_id, scope_id)
        total_impr = sum(r["impressions"] for r in recs)
        total_clicks = sum(r["clicks"] for r in recs)
        total_spend = round(sum(r["spend_usd"] for r in recs), 2)
        deliv_ids = [r["delivery_id"] for r in recs]
        out_ids = [r["outcome_report_id"] for r in recs if r["outcome_report_id"]]
        sec_ids = [r["secondary_report_id"] for r in recs if r["secondary_report_id"]]

        # Pool primary outcomes if all confirmed
        prim_statuses = [r["primary"]["status"] for r in recs]
        if all(st == "confirmed" for st in prim_statuses):
            total_out = sum(int(r["qualifying_outcomes"]) for r in recs)
            primary_info = _compute_primary_metric(
                objective=request["objective"],
                spend_usd=total_spend,
                qualifying_outcomes=total_out,
                unit_value=unit_value_override
                if unit_value_override is not None
                else request.get("outcome_value_usd"),
                incentive_cost=incentive_override
                if incentive_override is not None
                else (request.get("incentive_cost_usd") or 0.0),
            )
            qual_out: Optional[int] = total_out
        else:
            status = "pending" if any(st == "pending" for st in prim_statuses) else "unavailable"
            primary_info = {
                "name": request["objective"],
                "value": None,
                "unit": _objective_unit(request["objective"]),
                "status": status,
            }
            qual_out = None

        # Pool secondary numerator/denominator if all confirmed
        sec_statuses = [r["secondary"]["status"] for r in recs]
        if all(st == "confirmed" for st in sec_statuses):
            tot_num = sum(int(r["secondary"]["numerator"]) for r in recs)
            tot_den = sum(int(r["secondary"]["denominator"]) for r in recs)
            if tot_den > 0:
                rate_pct = round(100.0 * tot_num / tot_den, 2)
                meets = check_secondary_limit(
                    tot_num,
                    tot_den,
                    request["secondary_operator"],
                    request["secondary_limit_pct"],
                )
                secondary_info = {
                    "name": request["secondary_metric"],
                    "value": rate_pct,
                    "unit": "percent",
                    "status": "confirmed",
                    "operator": request["secondary_operator"],
                    "limit": request["secondary_limit_pct"],
                    "meets_limit": meets,
                    "numerator": tot_num,
                    "denominator": tot_den,
                }
            else:
                secondary_info = {
                    "name": request["secondary_metric"],
                    "value": None,
                    "unit": "percent",
                    "status": "unavailable",
                    "operator": request["secondary_operator"],
                    "limit": request["secondary_limit_pct"],
                    "meets_limit": None,
                }
        else:
            status = "pending" if any(st == "pending" for st in sec_statuses) else "unavailable"
            secondary_info = {
                "name": request["secondary_metric"],
                "value": None,
                "unit": "percent",
                "status": status,
                "operator": request["secondary_operator"],
                "limit": request["secondary_limit_pct"],
                "meets_limit": None,
            }

        merged_funnel: Dict[str, int] = defaultdict(int)
        decoy_notes: List[str] = []
        for r in recs:
            for ev, ev_info in r["funnel_events"].items():
                if ev_info["count"] is not None:
                    merged_funnel[ev] += int(ev_info["count"])
            decoy_notes.extend(r["decoy_notes"])

        pooled = {
            "delivery_id": deliv_ids[0],
            "delivery_ids": deliv_ids,
            "pooled_deliveries": len(recs),
            "per_delivery": recs,
            "scope_id": scope_id,
            "ad_id": ad_id,
            "delivery_date": max(r["delivery_date"] for r in recs),
            "impressions": total_impr,
            "clicks": total_clicks,
            "interactions": sum(r["interactions"] or 0 for r in recs),
            "video_starts": sum(r["video_starts"] or 0 for r in recs),
            "spend_usd": total_spend,
            "ctr_pct": round(100.0 * total_clicks / total_impr, 2) if total_impr > 0 else None,
            "cpc_usd": round(total_spend / total_clicks, 2) if total_clicks > 0 else None,
            "cpm_usd": round(1000.0 * total_spend / total_impr, 2) if total_impr > 0 else None,
            "qualifying_outcomes": qual_out,
            "primary": primary_info,
            "secondary": secondary_info,
            "funnel_events": {k: {"count": v} for k, v in merged_funnel.items()},
            "decoy_notes": decoy_notes,
            "outcome_report_id": out_ids[0] if out_ids else None,
            "outcome_report_ids": out_ids,
            "outcome_settles_on": next((r["outcome_settles_on"] for r in recs if r["outcome_settles_on"]), None),
            "outcome_definition": next((r["outcome_definition"] for r in recs if r["outcome_definition"]), None),
            "secondary_report_id": sec_ids[0] if sec_ids else None,
            "secondary_report_ids": sec_ids,
            "secondary_settles_on": next((r["secondary_settles_on"] for r in recs if r["secondary_settles_on"]), None),
            "secondary_window_days": recs[0].get("secondary_window_days"),
            "secondary_ci_95": wilson_ci(
                secondary_info.get("numerator", 0), secondary_info.get("denominator", 0)
            )
            if secondary_info.get("denominator")
            else None,
            "max_tolerable_numerator": max_tolerable_numerator(
                secondary_info.get("denominator", 0),
                request["secondary_operator"],
                request["secondary_limit_pct"],
            )
            if secondary_info.get("denominator")
            else None,
        }
        pooled["uncertainty_flags"] = _build_uncertainty_flags(pooled)
        aggregated.append(pooled)
    return aggregated


def _objective_unit(objective: str) -> str:
    if objective in ("cost_per_outcome", "net_value"):
        return "USD"
    return "count"


def _compute_primary_metric(
    objective: str,
    spend_usd: float,
    qualifying_outcomes: int,
    unit_value: Optional[float],
    incentive_cost: float = 0.0,
) -> Dict[str, Any]:
    if objective == "cost_per_outcome":
        if qualifying_outcomes <= 0:
            return {"name": "cost_per_outcome", "value": None, "unit": "USD", "status": "unavailable"}
        return {
            "name": "cost_per_outcome",
            "value": round(spend_usd / qualifying_outcomes, 2),
            "unit": "USD",
            "status": "confirmed",
        }
    if objective == "max_confirmed_outcomes":
        return {
            "name": "max_confirmed_outcomes",
            "value": int(qualifying_outcomes),
            "unit": "count",
            "status": "confirmed",
        }
    if objective == "net_value":
        if unit_value is None:
            return {"name": "net_value", "value": None, "unit": "USD", "status": "unavailable"}
        net_val = round(qualifying_outcomes * (float(unit_value) - float(incentive_cost)) - spend_usd, 2)
        return {
            "name": "net_value",
            "value": net_val,
            "unit": "USD",
            "status": "confirmed",
        }
    return {"name": objective, "value": None, "unit": "USD", "status": "unavailable"}


def _build_uncertainty_flags(rec: Dict[str, Any]) -> List[str]:
    flags: List[str] = []
    if rec["primary"]["status"] == "pending":
        flags.append("primary_pending")
    elif rec["primary"]["status"] == "unavailable":
        flags.append("primary_unavailable")
    if rec["secondary"]["status"] == "pending":
        flags.append("secondary_pending")
    elif rec["secondary"]["status"] == "unavailable":
        flags.append("secondary_unavailable")
    q = rec.get("qualifying_outcomes")
    if q is not None and 0 < q < 10:
        flags.append("small_outcome_sample")
    den = rec["secondary"].get("denominator")
    if den is not None and 0 < den < 20:
        flags.append("small_secondary_cohort")
    if rec.get("decoy_notes"):
        flags.append("has_dashboard_placeholder_decoy")
    return flags


def format_decision_metric_entry(rec: Dict[str, Any]) -> Dict[str, Any]:
    """Convert internal aggregated metric dict to exact output.csv decision_metrics_json object."""
    sec = dict(rec["secondary"])
    entry: Dict[str, Any] = {
        "ad_variant_id": rec["ad_id"],
        "scope": {"scope_id": rec["scope_id"]},
        "spend_usd": rec["spend_usd"],
        "qualifying_outcomes": rec["qualifying_outcomes"],
        "primary": dict(rec["primary"]),
        "secondary": sec,
    }
    return entry


def calculate_reservation_projection(
    reservation_price_usd: float,
    hist_spend_usd: float,
    hist_outcomes: int,
    contribution_per_outcome_usd: float,
    incentive_per_outcome_usd: float = 0.0,
) -> Dict[str, Any]:
    """Floor-projected net value for fixed-price reservations (e.g. full-budget alternatives)."""
    if hist_spend_usd <= 0:
        return {"error": "Historical spend must be positive"}
    outcomes_per_dollar = hist_outcomes / hist_spend_usd
    projected_outcomes = int(math.floor(reservation_price_usd * outcomes_per_dollar + 1e-9))
    net_contrib_per_order = contribution_per_outcome_usd - incentive_per_outcome_usd
    total_contribution = round(projected_outcomes * net_contrib_per_order, 2)
    net_value = round(total_contribution - reservation_price_usd, 2)
    return {
        "reservation_price_usd": reservation_price_usd,
        "historical_outcomes_per_dollar": round(outcomes_per_dollar, 6),
        "projected_whole_outcomes": projected_outcomes,
        "net_contribution_per_outcome_usd": round(net_contrib_per_order, 4),
        "total_contribution_usd": total_contribution,
        "projected_net_value_usd": net_value,
        "positive_net_value": net_value > 0,
    }
