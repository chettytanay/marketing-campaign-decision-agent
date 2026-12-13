"""Independent deterministic plan verifier enforcing constraints, math, and cutoff compliance."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .data_layer import DataRepository
from .metrics import aggregate_scope_ad_metrics
from .optimizer import compute_pair_cap, resolve_effective_ad_limits


VALID_METRIC_STATUSES = {"confirmed", "pending", "unavailable", "partial_window", "projected"}


@dataclass
class VerificationResult:
    passed: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {"passed": self.passed, "errors": self.errors, "warnings": self.warnings}


def verify_plan(
    request: Dict[str, Any],
    plan: Dict[str, Any],
    repo: DataRepository,
    allow_custom_net_value_terms: bool = True,
) -> VerificationResult:
    """Validate a structured campaign plan against all schema, constraint, math, and cutoff rules."""
    errors: List[str] = []
    warnings: List[str] = []

    case_id = request["case_id"]
    campaign_id = request["campaign_id"]
    as_of = request["as_of"]
    budget_usd = float(request["budget_usd"])

    # 1. Required top-level keys & types
    required_list_keys = [
        "allocations_json",
        "decision_metrics_json",
        "creative_recommendations_json",
        "comparisons_json",
        "evidence_refs_json",
    ]
    for k in required_list_keys:
        if k not in plan or not isinstance(plan[k], list):
            errors.append(f"Field '{k}' must be a JSON array (list).")
    if "unallocated_budget_usd" not in plan or not isinstance(
        plan["unallocated_budget_usd"], (int, float)
    ):
        errors.append("Field 'unallocated_budget_usd' must be a number.")
    if "rationale" not in plan or not isinstance(plan["rationale"], str) or not plan["rationale"].strip():
        errors.append("Field 'rationale' must be a non-empty string.")

    if errors:
        return VerificationResult(passed=False, errors=errors, warnings=warnings)

    # Load ground-truth cutoff-filtered records
    scopes = repo.get_case_scopes(case_id)
    scope_map = {s["scope_id"]: s for s in scopes}
    scope_ids = list(scope_map.keys())
    ads = repo.get_campaign_ads(campaign_id, include_peer=True)
    ads_by_id = {a["ad_id"]: a for a in ads}
    deliveries = repo.get_deliveries(scope_ids, as_of)
    deliv_ids = [d["delivery_id"] for d in deliveries]
    outcomes = repo.get_outcome_reports(deliv_ids, as_of)
    secondaries = repo.get_secondary_reports(deliv_ids, as_of)
    ad_limits = repo.get_ad_limits(scope_ids, as_of)
    active_limits = resolve_effective_ad_limits(ad_limits, as_of)
    valid_source_ids = repo.get_valid_source_ids(case_id, campaign_id, as_of)

    agg_metrics = aggregate_scope_ad_metrics(deliveries, outcomes, secondaries, request)
    metrics_by_pair: Dict[Tuple[str, str], Dict[str, Any]] = {
        (m["ad_id"], m["scope_id"]): m for m in agg_metrics
    }

    # 2. Verify allocations_json & budget reconciliation
    alloc_list: List[Dict[str, Any]] = plan["allocations_json"]
    unallocated = float(plan["unallocated_budget_usd"])
    if unallocated < -1e-6:
        errors.append(f"unallocated_budget_usd cannot be negative ({unallocated}).")

    total_alloc = 0.0
    scope_totals: Dict[str, float] = defaultdict(float)
    seen_pairs: set[Tuple[str, str]] = set()

    for idx, item in enumerate(alloc_list):
        if not isinstance(item, dict):
            errors.append(f"allocations_json[{idx}] must be an object.")
            continue
        aid = item.get("ad_variant_id")
        sc_obj = item.get("scope")
        amt = item.get("allocation_usd")
        if not isinstance(aid, str) or not isinstance(sc_obj, dict) or not isinstance(amt, (int, float)):
            errors.append(
                f"allocations_json[{idx}] must have ad_variant_id (str), scope (dict), allocation_usd (number)."
            )
            continue
        sid = sc_obj.get("scope_id")
        if not isinstance(sid, str):
            errors.append(f"allocations_json[{idx}].scope.scope_id must be a string.")
            continue
        amt_f = float(amt)
        if amt_f <= 0:
            errors.append(f"allocations_json[{idx}] allocation_usd must be > 0 (got {amt_f}).")
        if (aid, sid) in seen_pairs:
            errors.append(f"Duplicate allocation for ({aid}, {sid}). Combine into one row.")
        seen_pairs.add((aid, sid))
        total_alloc += amt_f
        scope_totals[sid] += amt_f

        ad = ads_by_id.get(aid)
        if ad is None:
            errors.append(f"Allocated ad '{aid}' does not belong to campaign '{campaign_id}'.")
        elif ad.get("ad_source") != "campaign":
            errors.append(f"Allocated ad '{aid}' is a peer ad (cannot fund peer ads).")

        sc = scope_map.get(sid)
        if sc is None:
            errors.append(f"Allocated scope '{sid}' does not belong to case '{case_id}'.")
        elif sc.get("eligible") != 1:
            errors.append(f"Allocated scope '{sid}' is INELIGIBLE (eligible={sc.get('eligible')}).")

        # Ad limit & capacity checks
        ad_lim = active_limits.get((sid, aid))
        pair_cap, rem_cap = compute_pair_cap(sc or {}, ad_lim)
        if pair_cap is not None and amt_f > pair_cap + 1e-6:
            errors.append(
                f"Allocation ${amt_f} for ({aid}, {sid}) exceeds effective cap ${pair_cap}."
            )
        if rem_cap is not None and rem_cap == 0:
            errors.append(f"Allocated ({aid}, {sid}) has remaining_capacity=0.")

        # Performance & secondary limit checks
        m = metrics_by_pair.get((aid, sid))
        if m is None:
            errors.append(f"Allocated ({aid}, {sid}) has no historical delivery report by {as_of}.")
        else:
            custom_nv = allow_custom_net_value_terms and request["objective"] == "net_value" and request.get("outcome_value_usd") is None
            if m["primary"]["status"] != "confirmed" and not (custom_nv and m["qualifying_outcomes"] is not None):
                errors.append(
                    f"Allocated ({aid}, {sid}) primary status is '{m['primary']['status']}', must be 'confirmed'."
                )
            elif m["qualifying_outcomes"] is None or int(m["qualifying_outcomes"]) <= 0:
                errors.append(f"Allocated ({aid}, {sid}) has 0 qualifying outcomes.")
            if m["secondary"]["status"] != "confirmed":
                errors.append(
                    f"Allocated ({aid}, {sid}) secondary status is '{m['secondary']['status']}', must be 'confirmed'."
                )
            elif m["secondary"].get("meets_limit") is not True:
                errors.append(
                    f"Allocated ({aid}, {sid}) VIOLATES secondary limit ({m['secondary'].get('value')}% vs {request['secondary_operator']} {request['secondary_limit_pct']}%)."
                )

    for sid, s_sum in scope_totals.items():
        sc = scope_map.get(sid)
        if sc and sc.get("max_spend_usd") is not None:
            if s_sum > float(sc["max_spend_usd"]) + 1e-6:
                errors.append(
                    f"Total spend ${s_sum} in scope '{sid}' exceeds scope max_spend_usd ${sc['max_spend_usd']}."
                )

    if abs((total_alloc + unallocated) - budget_usd) > 0.02:
        errors.append(
            f"Budget mismatch: allocations ({total_alloc}) + unallocated ({unallocated}) != budget_usd ({budget_usd})."
        )

    # 3. Verify decision_metrics_json
    dm_list: List[Dict[str, Any]] = plan["decision_metrics_json"]
    if not dm_list and agg_metrics:
        errors.append(
            "decision_metrics_json cannot be empty when delivery records exist; report evaluated eligible-scope pairs."
        )
    for idx, dm in enumerate(dm_list):
        if not isinstance(dm, dict):
            errors.append(f"decision_metrics_json[{idx}] must be an object.")
            continue
        aid = dm.get("ad_variant_id")
        sc_obj = dm.get("scope") or {}
        sid = sc_obj.get("scope_id") if isinstance(sc_obj, dict) else None
        prim = dm.get("primary")
        sec = dm.get("secondary")
        if not isinstance(aid, str) or not isinstance(sid, str) or not isinstance(prim, dict) or not isinstance(sec, dict):
            errors.append(f"decision_metrics_json[{idx}] missing required fields.")
            continue
        for sub_name, sub in [("primary", prim), ("secondary", sec)]:
            if sub.get("status") not in VALID_METRIC_STATUSES:
                errors.append(
                    f"decision_metrics_json[{idx}].{sub_name}.status '{sub.get('status')}' invalid."
                )
        if sec.get("operator") != request["secondary_operator"]:
            errors.append(
                f"decision_metrics_json[{idx}].secondary.operator '{sec.get('operator')}' != '{request['secondary_operator']}'."
            )
        ref_m = metrics_by_pair.get((aid, sid))
        if ref_m is not None:
            if prim.get("status") != ref_m["primary"]["status"] and prim.get("status") != "projected":
                if not (allow_custom_net_value_terms and request["objective"] == "net_value"):
                    errors.append(
                        f"decision_metrics_json[{idx}] ({aid}, {sid}) primary status '{prim.get('status')}' != expected '{ref_m['primary']['status']}'."
                    )
            if prim.get("status") in ("pending", "unavailable") and prim.get("value") is not None:
                errors.append(
                    f"decision_metrics_json[{idx}] ({aid}, {sid}) primary value must be null when status is {prim.get('status')}."
                )
            if (
                prim.get("status") == "confirmed"
                and ref_m["primary"]["status"] == "confirmed"
                and ref_m["primary"]["value"] is not None
                and prim.get("value") is not None
            ):
                if not (allow_custom_net_value_terms and request["objective"] == "net_value"):
                    if abs(float(prim["value"]) - float(ref_m["primary"]["value"])) > 0.05:
                        errors.append(
                            f"decision_metrics_json[{idx}] ({aid}, {sid}) primary value {prim['value']} != calculated {ref_m['primary']['value']}."
                        )
            if sec.get("status") != ref_m["secondary"]["status"]:
                errors.append(
                    f"decision_metrics_json[{idx}] ({aid}, {sid}) secondary status '{sec.get('status')}' != expected '{ref_m['secondary']['status']}'."
                )
            if sec.get("status") in ("pending", "unavailable"):
                if sec.get("value") is not None or sec.get("meets_limit") is not None:
                    errors.append(
                        f"decision_metrics_json[{idx}] ({aid}, {sid}) secondary value and meets_limit must be null when {sec.get('status')}."
                    )
            elif sec.get("status") == "confirmed" and ref_m["secondary"]["status"] == "confirmed":
                if sec.get("meets_limit") != ref_m["secondary"]["meets_limit"]:
                    errors.append(
                        f"decision_metrics_json[{idx}] ({aid}, {sid}) secondary meets_limit {sec.get('meets_limit')} != expected {ref_m['secondary']['meets_limit']}."
                    )
                if sec.get("value") is not None and abs(float(sec["value"]) - float(ref_m["secondary"]["value"])) > 0.05:
                    errors.append(
                        f"decision_metrics_json[{idx}] ({aid}, {sid}) secondary value {sec['value']} != calculated {ref_m['secondary']['value']}."
                    )

    # 4. Verify creative_recommendations_json
    for idx, cr in enumerate(plan["creative_recommendations_json"]):
        if not isinstance(cr, dict):
            errors.append(f"creative_recommendations_json[{idx}] must be an object.")
            continue
        aid = cr.get("ad_variant_id")
        if aid is not None and aid not in ads_by_id:
            errors.append(f"creative_recommendations_json[{idx}].ad_variant_id '{aid}' not found in campaign ads.")
        if not isinstance(cr.get("element"), str) or not cr.get("element", "").strip():
            errors.append(f"creative_recommendations_json[{idx}].element must be non-empty string.")
        if not isinstance(cr.get("proposed_change"), str) or not cr.get("proposed_change", "").strip():
            errors.append(f"creative_recommendations_json[{idx}].proposed_change must be non-empty string.")
        sid_ref = cr.get("source_id")
        if sid_ref is not None and sid_ref not in valid_source_ids:
            errors.append(
                f"creative_recommendations_json[{idx}].source_id '{sid_ref}' is invalid or post-cutoff."
            )

    # 5. Verify comparisons_json
    for idx, cmp_obj in enumerate(plan["comparisons_json"]):
        if not isinstance(cmp_obj, dict):
            errors.append(f"comparisons_json[{idx}] must be an object.")
            continue
        st = cmp_obj.get("status")
        if st not in ("analyzed", "proposed"):
            errors.append(f"comparisons_json[{idx}].status must be 'analyzed' or 'proposed'.")
            continue
        for lf in ("arms", "varied", "held_fixed"):
            val = cmp_obj.get(lf)
            if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
                errors.append(f"comparisons_json[{idx}].{lf} must be a list of strings.")
        cid_ref = cmp_obj.get("comparison_id")
        if st == "analyzed":
            if not cid_ref or cid_ref not in valid_source_ids:
                errors.append(
                    f"comparisons_json[{idx}].comparison_id '{cid_ref}' invalid or post-cutoff."
                )
            if not isinstance(cmp_obj.get("finding"), str) or not cmp_obj.get("finding", "").strip():
                errors.append(f"comparisons_json[{idx}] analyzed comparison must include 'finding'.")
        else:
            if cid_ref is not None:
                errors.append(f"comparisons_json[{idx}] proposed comparison must set comparison_id=null.")
            if not isinstance(cmp_obj.get("decision_rule"), str) or not cmp_obj.get("decision_rule", "").strip():
                errors.append(f"comparisons_json[{idx}] proposed comparison must include 'decision_rule'.")

    # 6. Verify evidence_refs_json (zero future-data leakage + valid IDs)
    ev_list: List[Dict[str, Any]] = plan["evidence_refs_json"]
    if not ev_list:
        errors.append("evidence_refs_json cannot be empty; cite the evidence records used.")
    for idx, ev in enumerate(ev_list):
        if not isinstance(ev, dict):
            errors.append(f"evidence_refs_json[{idx}] must be an object.")
            continue
        src = ev.get("source_id")
        det = ev.get("detail")
        if not isinstance(src, str) or not src:
            errors.append(f"evidence_refs_json[{idx}].source_id must be a non-empty string.")
            continue
        if src not in valid_source_ids:
            errors.append(
                f"evidence_refs_json[{idx}].source_id '{src}' does not exist or is post-cutoff (as_of={as_of})."
            )
        if not isinstance(det, str) or not det.strip():
            errors.append(f"evidence_refs_json[{idx}].detail must be a non-empty string.")

    return VerificationResult(passed=len(errors) == 0, errors=errors, warnings=warnings)
