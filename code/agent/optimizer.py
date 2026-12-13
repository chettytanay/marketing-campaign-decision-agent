"""Deterministic budget optimization, cap resolution, and baseline allocators."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple


def resolve_effective_ad_limits(
    ad_limits: List[Dict[str, Any]], as_of: str
) -> Dict[Tuple[str, str], Dict[str, Any]]:
    """Resolve the active ad_limit per (scope_id, ad_id) as of cutoff (effective_on <= as_of)."""
    active: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for row in ad_limits:
        if row["reported_on"] <= as_of and row["effective_on"] <= as_of:
            key = (row["scope_id"], row["ad_id"])
            prev = active.get(key)
            if prev is None or (row["effective_on"], row["reported_on"], row["limit_id"]) >= (
                prev["effective_on"],
                prev["reported_on"],
                prev["limit_id"],
            ):
                active[key] = row
    return active


def compute_pair_cap(
    scope: Dict[str, Any],
    ad_limit: Optional[Dict[str, Any]],
) -> Tuple[Optional[float], Optional[int]]:
    """Compute effective max spend (USD) and remaining capacity for (ad_id, scope_id)."""
    caps: List[float] = []
    if scope.get("max_spend_usd") is not None:
        caps.append(float(scope["max_spend_usd"]))
    rem_cap: Optional[int] = None
    if ad_limit is not None:
        if ad_limit.get("max_spend_usd") is not None:
            caps.append(float(ad_limit["max_spend_usd"]))
        if ad_limit.get("remaining_capacity") is not None:
            rem_cap = int(ad_limit["remaining_capacity"])
            if rem_cap == 0:
                caps.append(0.0)
    return (min(caps) if caps else None, rem_cap)


def optimize_allocations(
    budget_usd: float,
    objective: str,
    scopes: List[Dict[str, Any]],
    candidate_metrics: List[Dict[str, Any]],
    ads_by_id: Dict[str, Dict[str, Any]],
    ad_limits: List[Dict[str, Any]],
    as_of: str,
    exclusive_full_budget: bool = False,
    excluded_ad_ids: Optional[List[str]] = None,
    excluded_scope_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Optimize campaign budget allocation across eligible, compliant (ad_id, scope_id) pairs."""
    scope_map = {s["scope_id"]: s for s in scopes}
    active_limits = resolve_effective_ad_limits(ad_limits, as_of)
    excl_ads = set(excluded_ad_ids or [])
    excl_scopes = set(excluded_scope_ids or [])

    eligible_candidates: List[Dict[str, Any]] = []
    rejected_candidates: List[Dict[str, Any]] = []

    for m in candidate_metrics:
        aid = m["ad_variant_id"] if "ad_variant_id" in m else m["ad_id"]
        sid = m["scope_id"]
        ad = ads_by_id.get(aid)
        sc = scope_map.get(sid)
        reasons: List[str] = []

        if ad is None or ad.get("ad_source") != "campaign":
            reasons.append("not_campaign_ad")
        if sc is None or sc.get("eligible") != 1:
            reasons.append("scope_ineligible")
        if aid in excl_ads:
            reasons.append("excluded_ad")
        if sid in excl_scopes:
            reasons.append("excluded_scope")

        prim = m["primary"]
        sec = m["secondary"]
        if prim["status"] != "confirmed":
            reasons.append(f"primary_{prim['status']}")
        elif m.get("qualifying_outcomes") is None or int(m["qualifying_outcomes"]) <= 0:
            reasons.append("zero_qualifying_outcomes")

        if sec["status"] != "confirmed":
            reasons.append(f"secondary_{sec['status']}")
        elif sec.get("meets_limit") is not True:
            reasons.append("secondary_limit_failed")

        ad_lim = active_limits.get((sid, aid))
        pair_cap, rem_cap = compute_pair_cap(sc or {}, ad_lim)
        if pair_cap is not None and pair_cap <= 0:
            reasons.append("zero_spend_or_capacity_cap")

        if objective == "net_value" and prim.get("value") is not None and float(prim["value"]) <= 0:
            reasons.append("non_positive_historical_net_value")

        if reasons:
            rejected_candidates.append({"ad_id": aid, "scope_id": sid, "reasons": reasons})
            continue

        spend = float(m["spend_usd"])
        outcomes = int(m["qualifying_outcomes"])
        eff_score: float
        if objective == "cost_per_outcome":
            eff_score = -(float(prim["value"]))  # lower CPO is better
        elif objective == "net_value":
            # Net contribution per dollar of spend
            eff_score = float(prim["value"]) / spend if spend > 0 else 0.0
        else:
            # max_confirmed_outcomes: rank by outcomes per dollar, tiebreak by confirmed count
            eff_score = (outcomes / spend) if spend > 0 else float(outcomes)

        eligible_candidates.append(
            {
                "ad_id": aid,
                "scope_id": sid,
                "pair_cap": pair_cap,
                "scope_cap": float(sc["max_spend_usd"]) if sc and sc.get("max_spend_usd") is not None else None,
                "remaining_capacity": rem_cap,
                "eff_score": eff_score,
                "primary_value": float(prim["value"]),
                "spend_usd": spend,
                "qualifying_outcomes": outcomes,
                "outcomes_per_dollar": round(outcomes / spend, 4) if spend > 0 else 0.0,
            }
        )

    # Sort best first deterministically
    eligible_candidates.sort(
        key=lambda x: (-x["eff_score"], -x["qualifying_outcomes"], x["ad_id"], x["scope_id"])
    )

    if exclusive_full_budget:
        if not eligible_candidates:
            return {
                "allocations": [],
                "unallocated_budget_usd": _clean_num(round(budget_usd, 2)),
                "ranked_candidates": eligible_candidates,
                "rejected_candidates": rejected_candidates,
            }
        best = eligible_candidates[0]
        cap = best["pair_cap"] if best["pair_cap"] is not None else budget_usd
        alloc_amt = round(min(budget_usd, cap), 2)
        if alloc_amt <= 0:
            allocs = []
            unalloc = round(budget_usd, 2)
        else:
            allocs = [
                {
                    "ad_variant_id": best["ad_id"],
                    "scope": {"scope_id": best["scope_id"]},
                    "allocation_usd": _clean_num(alloc_amt),
                }
            ]
            unalloc = round(budget_usd - alloc_amt, 2)
        return {
            "allocations": allocs,
            "unallocated_budget_usd": _clean_num(unalloc),
            "ranked_candidates": eligible_candidates,
            "rejected_candidates": rejected_candidates,
        }

    # Multi-scope greedy allocation respecting both scope_cap and pair_cap
    remaining_budget = float(budget_usd)
    scope_used: Dict[str, float] = defaultdict(float)
    allocations: List[Dict[str, Any]] = []

    for c in eligible_candidates:
        if remaining_budget <= 1e-9:
            break
        sid = c["scope_id"]
        aid = c["ad_id"]
        cap = c["pair_cap"] if c["pair_cap"] is not None else remaining_budget
        if c["scope_cap"] is not None:
            scope_rem = max(0.0, c["scope_cap"] - scope_used[sid])
            cap = min(cap, scope_rem)
        alloc = round(min(remaining_budget, cap), 2)
        if alloc <= 0:
            continue
        allocations.append(
            {
                "ad_variant_id": aid,
                "scope": {"scope_id": sid},
                "allocation_usd": _clean_num(alloc),
            }
        )
        scope_used[sid] += alloc
        remaining_budget = round(remaining_budget - alloc, 2)

    return {
        "allocations": allocations,
        "unallocated_budget_usd": _clean_num(max(0.0, remaining_budget)),
        "ranked_candidates": eligible_candidates,
        "rejected_candidates": rejected_candidates,
    }


def select_reservation_allocation(
    budget_usd: float,
    scopes: List[Dict[str, Any]],
    candidate_metrics: List[Dict[str, Any]],
    ads_by_id: Dict[str, Dict[str, Any]],
    ad_limits: List[Dict[str, Any]],
    as_of: str,
    projections: List[Dict[str, Any]],
    excluded_ad_ids: Optional[List[str]] = None,
    excluded_scope_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Select the single highest-net-value compliant full-budget reservation projection."""
    scope_map = {s["scope_id"]: s for s in scopes}
    active_limits = resolve_effective_ad_limits(ad_limits, as_of)
    pair_map = {(m["ad_id"], m["scope_id"]): m for m in candidate_metrics}
    excl_ads = set(excluded_ad_ids or [])
    excl_scopes = set(excluded_scope_ids or [])

    valid: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []

    for proj in projections:
        aid = proj.get("ad_id")
        sid = proj.get("scope_id")
        if not aid or not sid:
            continue
        reasons: List[str] = []
        ad = ads_by_id.get(aid)
        sc = scope_map.get(sid)
        m = pair_map.get((aid, sid))

        if ad is None or ad.get("ad_source") != "campaign":
            reasons.append("not_campaign_ad")
        if sc is None or sc.get("eligible") != 1:
            reasons.append("scope_ineligible")
        if aid in excl_ads:
            reasons.append("excluded_ad")
        if sid in excl_scopes:
            reasons.append("excluded_scope")
        if m is None or m.get("qualifying_outcomes") is None or int(m["qualifying_outcomes"]) <= 0:
            reasons.append("missing_or_zero_outcomes")
        elif m["secondary"]["status"] != "confirmed" or m["secondary"].get("meets_limit") is not True:
            reasons.append("secondary_not_confirmed_or_failed")

        price = proj.get("reservation_price_usd")
        if price is None or float(price) <= 0:
            reasons.append("non_positive_reservation_price")
        elif float(price) > float(budget_usd) + 1e-9:
            reasons.append("exceeds_budget")

        pair_cap, rem_cap = compute_pair_cap(sc or {}, active_limits.get((sid, aid)))
        if rem_cap is not None and rem_cap == 0:
            reasons.append("zero_remaining_capacity")
        if pair_cap is not None and price is not None and float(price) > pair_cap + 1e-9:
            reasons.append("exceeds_pair_cap")

        if not proj.get("positive_net_value"):
            reasons.append("non_positive_projected_net_value")

        if reasons:
            rejected.append({"ad_id": aid, "scope_id": sid, "reasons": reasons})
            continue

        valid.append(
            {
                "ad_id": aid,
                "scope_id": sid,
                "reservation_price_usd": float(price),
                "projected_net_value_usd": float(proj["projected_net_value_usd"]),
            }
        )

    valid.sort(key=lambda x: (-x["projected_net_value_usd"], x["ad_id"], x["scope_id"]))
    if not valid:
        return {
            "allocations": [],
            "unallocated_budget_usd": _clean_num(round(budget_usd, 2)),
            "ranked_candidates": valid,
            "rejected_candidates": rejected,
        }

    best = valid[0]
    alloc_amt = round(best["reservation_price_usd"], 2)
    return {
        "allocations": [
            {
                "ad_variant_id": best["ad_id"],
                "scope": {"scope_id": best["scope_id"]},
                "allocation_usd": _clean_num(alloc_amt),
            }
        ],
        "unallocated_budget_usd": _clean_num(max(0.0, round(budget_usd - alloc_amt, 2))),
        "ranked_candidates": valid,
        "rejected_candidates": rejected,
    }


def baseline_equal_eligible(
    budget_usd: float,
    scopes: List[Dict[str, Any]],
    candidate_metrics: List[Dict[str, Any]],
    ads_by_id: Dict[str, Dict[str, Any]],
    ad_limits: List[Dict[str, Any]],
    as_of: str,
) -> Dict[str, Any]:
    """Baseline 1: Equal allocation across all eligible campaign (ad, scope) pairs."""
    scope_map = {s["scope_id"]: s for s in scopes}
    active_limits = resolve_effective_ad_limits(ad_limits, as_of)
    pairs = []
    for m in candidate_metrics:
        aid, sid = m["ad_id"], m["scope_id"]
        sc = scope_map.get(sid)
        ad = ads_by_id.get(aid)
        if not sc or sc.get("eligible") != 1 or not ad or ad.get("ad_source") != "campaign":
            continue
        cap, _ = compute_pair_cap(sc, active_limits.get((sid, aid)))
        if cap is not None and cap <= 0:
            continue
        pairs.append((aid, sid, cap))
    if not pairs:
        return {"allocations": [], "unallocated_budget_usd": _clean_num(round(budget_usd, 2))}

    share = round(budget_usd / len(pairs), 2)
    rem = budget_usd
    scope_used: Dict[str, float] = defaultdict(float)
    allocs = []
    for aid, sid, cap in pairs:
        sc_cap = scope_map[sid].get("max_spend_usd")
        sc_rem = (float(sc_cap) - scope_used[sid]) if sc_cap is not None else rem
        amt = round(min(share, rem, cap if cap is not None else rem, max(0.0, sc_rem)), 2)
        if amt > 0:
            allocs.append(
                {"ad_variant_id": aid, "scope": {"scope_id": sid}, "allocation_usd": _clean_num(amt)}
            )
            scope_used[sid] += amt
            rem = round(rem - amt, 2)
    return {"allocations": allocs, "unallocated_budget_usd": _clean_num(max(0.0, rem))}


def baseline_naive_ctr(
    budget_usd: float,
    scopes: List[Dict[str, Any]],
    candidate_metrics: List[Dict[str, Any]],
    ads_by_id: Dict[str, Dict[str, Any]],
    ad_limits: List[Dict[str, Any]],
    as_of: str,
) -> Dict[str, Any]:
    """Baseline 2: Naive CTR greedy (ignores downstream outcomes and secondary limits)."""
    scope_map = {s["scope_id"]: s for s in scopes}
    active_limits = resolve_effective_ad_limits(ad_limits, as_of)
    cands = []
    for m in candidate_metrics:
        aid, sid = m["ad_id"], m["scope_id"]
        sc = scope_map.get(sid)
        ad = ads_by_id.get(aid)
        if not sc or sc.get("eligible") != 1 or not ad or ad.get("ad_source") != "campaign":
            continue
        cap, _ = compute_pair_cap(sc, active_limits.get((sid, aid)))
        if cap is not None and cap <= 0:
            continue
        cands.append((-(m.get("ctr_pct") or 0.0), aid, sid, cap))
    cands.sort()
    rem = budget_usd
    scope_used: Dict[str, float] = defaultdict(float)
    allocs = []
    for _, aid, sid, cap in cands:
        if rem <= 1e-9:
            break
        sc_cap = scope_map[sid].get("max_spend_usd")
        sc_rem = (float(sc_cap) - scope_used[sid]) if sc_cap is not None else rem
        amt = round(min(rem, cap if cap is not None else rem, max(0.0, sc_rem)), 2)
        if amt > 0:
            allocs.append(
                {"ad_variant_id": aid, "scope": {"scope_id": sid}, "allocation_usd": _clean_num(amt)}
            )
            scope_used[sid] += amt
            rem = round(rem - amt, 2)
    return {"allocations": allocs, "unallocated_budget_usd": _clean_num(max(0.0, rem))}


def _clean_num(val: float) -> Any:
    if abs(val - round(val)) < 1e-9:
        return int(round(val))
    return round(val, 2)
