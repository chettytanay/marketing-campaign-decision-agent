"""OpenAI-compatible function-calling tool schemas and dispatcher for the agent."""

from __future__ import annotations

import copy
import json
from typing import Any, Dict, List, Optional

from .creative import CreativeInspector, format_video_segments
from .data_layer import DataRepository
from .experiments import analyze_ab_tests, evaluate_test_feasibility
from .metrics import (
    aggregate_scope_ad_metrics,
    calculate_reservation_projection,
    format_decision_metric_entry,
)
from .optimizer import (
    optimize_allocations,
    resolve_effective_ad_limits,
    select_reservation_allocation,
)
from .verifier import verify_plan


TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_case_dossier",
            "description": (
                "Retrieve the complete cutoff-filtered dossier for the current case: campaign brief, "
                "all case scopes (with eligibility and spend caps), all campaign ads (with copy, CTA, "
                "media paths, and ad_limits both active now and scheduled after as_of), computed "
                "performance metrics per (ad_id, scope_id) including primary/secondary values, statuses, "
                "denominators, uncertainty flags, plus counts of available A/B tests, video segments, and peer ads."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_completed_ab_tests",
            "description": (
                "Retrieve and analyze all completed A/B comparisons visible by the case as_of cutoff, "
                "including arm-level deliveries, pooled primary/secondary metrics, changed_element, "
                "held_fixed, assignment_method, and Fisher exact statistical test notes."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_video_segments",
            "description": (
                "Retrieve timestamped video segment metrics (MM:SS-MM:SS, retention %, dropoff %, CTA clicks) "
                "for video deliveries in this case visible as of cutoff."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "ad_id": {
                        "type": "string",
                        "description": "Optional ad_id filter.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "inspect_creative_asset",
            "description": (
                "Run multimodal vision inspection on an ad's attached image(s), carousel frames, or video "
                "frames (optionally at specific millisecond timestamps) to inspect visual text, demo timing, "
                "and creative details."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "ad_id": {"type": "string", "description": "Ad ID to inspect (campaign or peer)."},
                    "timestamps_ms": {
                        "type": "array",
                        "items": {"type": "integer"},
                        "description": "Optional millisecond timestamps for video frame extraction.",
                    },
                    "focus_question": {
                        "type": "string",
                        "description": "Specific visual question to answer from the creative.",
                    },
                },
                "required": ["ad_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_peer_benchmarks",
            "description": (
                "Retrieve competitor/peer ads, scopes, deliveries, and performance metrics for this campaign "
                "visible as of cutoff, to evaluate comparability and creative ideas."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_budget_and_scenarios",
            "description": (
                "Deterministic Python calculator for: (1) optimal compliant budget allocation respecting "
                "all eligibility, scope caps, ad_limits, and secondary limits; (2) custom per-ad net_value "
                "terms or full-budget reservation projections; (3) proposed A/B test cost, shortfall, and "
                "deadline feasibility."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "exclusive_full_budget": {
                        "type": "boolean",
                        "description": "True if candidate reservations are mutually exclusive full-budget alternatives.",
                    },
                    "excluded_ad_ids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional ad IDs to exclude (e.g. creative mismatch discovered visually).",
                    },
                    "excluded_scope_ids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional scope IDs to exclude.",
                    },
                    "custom_per_ad_terms": {
                        "type": "object",
                        "description": (
                            "Optional map ad_id -> {unit_value_usd, incentive_cost_usd} when question or "
                            "ad_limits specifies per-ad signed contribution terms."
                        ),
                    },
                    "reservation_projections": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "ad_id": {"type": "string"},
                                "scope_id": {"type": "string"},
                                "reservation_price_usd": {"type": "number"},
                                "contribution_per_outcome_usd": {"type": "number"},
                                "incentive_per_outcome_usd": {"type": "number"},
                            },
                            "required": [
                                "ad_id",
                                "scope_id",
                                "reservation_price_usd",
                                "contribution_per_outcome_usd",
                            ],
                        },
                        "description": "Optional list of full-budget reservation projection scenarios.",
                    },
                    "test_feasibility": {
                        "type": "object",
                        "properties": {
                            "available_budget_usd": {"type": "number"},
                            "arm_a_cost_usd": {"type": "number"},
                            "arm_b_cost_usd": {"type": "number"},
                            "one_time_fee_usd": {"type": "number"},
                            "start_date": {"type": "string"},
                            "delivery_days": {"type": "integer"},
                            "reporting_window_days": {"type": "integer"},
                            "target_use_date": {"type": "string"},
                            "min_per_arm_usd": {"type": "number"},
                        },
                        "description": "Optional proposed A/B test cost & deadline feasibility calculation.",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "validate_plan",
            "description": (
                "Run the independent verifier on your complete draft output plan before returning it. "
                "Checks eligibility, spend limits, budget sum, secondary limits, metric math, schema, and "
                "zero future-data leakage."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "plan": {
                        "type": "object",
                        "description": "Full output object with all 7 output fields (excluding case_id).",
                    }
                },
                "required": ["plan"],
            },
        },
    },
]


class CaseToolExecutor:
    """Binds tool calls for one specific marketing request with strict cutoff enforcement."""

    def __init__(
        self,
        request: Dict[str, Any],
        repo: DataRepository,
        creative_inspector: CreativeInspector,
    ) -> None:
        self.request = request
        self.repo = repo
        self.creative = creative_inspector
        self.case_id = request["case_id"]
        self.campaign_id = request["campaign_id"]
        self.as_of = request["as_of"]

        # Preload case-scoped slices once per case
        self.brief = repo.get_campaign_brief(self.campaign_id)
        self.scopes = repo.get_case_scopes(self.case_id)
        self.scope_ids = [s["scope_id"] for s in self.scopes]
        self.ads = repo.get_campaign_ads(self.campaign_id, include_peer=True)
        self.ads_by_id = {a["ad_id"]: a for a in self.ads}
        self.deliveries = repo.get_deliveries(self.scope_ids, self.as_of)
        self.deliv_ids = [d["delivery_id"] for d in self.deliveries]
        self.outcomes = repo.get_outcome_reports(self.deliv_ids, self.as_of)
        self.secondaries = repo.get_secondary_reports(self.deliv_ids, self.as_of)
        self.ad_limits = repo.get_ad_limits(self.scope_ids, self.as_of)
        self.ab_rows = repo.get_ab_tests(self.deliv_ids, self.as_of)
        self.valid_comparison_ids: List[str] = sorted(
            {r["comparison_id"] for r in self.ab_rows}
        )
        arm_map: Dict[str, set[str]] = {}
        for row in self.ab_rows:
            arm_map.setdefault(row["comparison_id"], set()).add(row["arm_id"])
        self.valid_ab_arm_map: Dict[str, List[str]] = {
            cid: sorted(arms) for cid, arms in sorted(arm_map.items())
        }
        self.video_segs = repo.get_video_segments(self.deliv_ids, self.as_of)
        self.peer_info = repo.get_peer_deliveries_for_campaign(self.campaign_id, self.as_of)
        self.agg_metrics = aggregate_scope_ad_metrics(
            self.deliveries, self.outcomes, self.secondaries, self.request
        )
        self.default_optimization = optimize_allocations(
            budget_usd=float(self.request["budget_usd"]),
            objective=self.request["objective"],
            scopes=self.scopes,
            candidate_metrics=self.agg_metrics,
            ads_by_id=self.ads_by_id,
            ad_limits=self.ad_limits,
            as_of=self.as_of,
        )
        self._authoritative_optimization: Dict[str, Any] = copy.deepcopy(self.default_optimization)
        self._authoritative_source: str = "default_optimization"
        self._authoritative_args: Dict[str, Any] = {}

    def get_authoritative_allocation(self) -> Dict[str, Any]:
        """Return the current authoritative optimizer allocation and source metadata."""
        return {
            "allocations": copy.deepcopy(self._authoritative_optimization["allocations"]),
            "unallocated_budget_usd": self._authoritative_optimization["unallocated_budget_usd"],
            "source": self._authoritative_source,
            "args": copy.deepcopy(self._authoritative_args),
        }

    def get_valid_comparison_ids(self) -> List[str]:
        """Return exact completed A/B comparison IDs visible as of cutoff."""
        return list(self.valid_comparison_ids)

    def get_valid_ab_arm_map(self) -> Dict[str, List[str]]:
        """Return mapping of valid completed comparison_id -> sorted arm_ids."""
        return copy.deepcopy(self.valid_ab_arm_map)

    def execute(self, name: str, args: Dict[str, Any]) -> str:
        try:
            if name == "get_case_dossier":
                res = self._get_case_dossier()
            elif name == "get_completed_ab_tests":
                res = self._get_completed_ab_tests()
            elif name == "get_video_segments":
                res = self._get_video_segments(ad_id=args.get("ad_id"))
            elif name == "inspect_creative_asset":
                res = self._inspect_creative_asset(
                    ad_id=args["ad_id"],
                    timestamps_ms=args.get("timestamps_ms"),
                    focus_question=args.get("focus_question", ""),
                )
            elif name == "get_peer_benchmarks":
                res = self._get_peer_benchmarks()
            elif name == "calculate_budget_and_scenarios":
                res = self._calculate_budget_and_scenarios(args)
            elif name == "validate_plan":
                vr = verify_plan(self.request, args.get("plan", {}), self.repo)
                res = vr.to_dict()
            else:
                res = {"error": f"Unknown tool: {name}"}
        except Exception as exc:
            res = {"error": f"Tool '{name}' execution error: {type(exc).__name__}: {exc}"}
        return json.dumps(res, ensure_ascii=False)

    def _get_case_dossier(self) -> Dict[str, Any]:
        active_limits = resolve_effective_ad_limits(self.ad_limits, self.as_of)
        future_limits = [l for l in self.ad_limits if not l["effective_now"]]

        formatted_ads = []
        for a in self.ads:
            if a["ad_source"] == "campaign":
                formatted_ads.append(
                    {
                        "ad_id": a["ad_id"],
                        "ad_copy": a["ad_copy"],
                        "cta": a["cta"],
                        "media_paths": a["media_paths"],
                        "media_exists": a["media_exists"],
                    }
                )

        # Attach active ad limits & formatted decision metric template per pair
        enriched_metrics = []
        for m in self.agg_metrics:
            lim = active_limits.get((m["scope_id"], m["ad_id"]))
            enriched_metrics.append(
                {
                    "ad_id": m["ad_id"],
                    "scope_id": m["scope_id"],
                    "delivery_ids": m["delivery_ids"],
                    "delivery_date": m["delivery_date"],
                    "impressions": m["impressions"],
                    "clicks": m["clicks"],
                    "ctr_pct": m["ctr_pct"],
                    "cpc_usd": m["cpc_usd"],
                    "cpm_usd": m["cpm_usd"],
                    "spend_usd": m["spend_usd"],
                    "qualifying_outcomes": m["qualifying_outcomes"],
                    "primary": m["primary"],
                    "secondary": m["secondary"],
                    "secondary_ci_95": m["secondary_ci_95"],
                    "max_tolerable_numerator": m["max_tolerable_numerator"],
                    "funnel_events": m["funnel_events"],
                    "decoy_notes": m["decoy_notes"],
                    "outcome_report_ids": m["outcome_report_ids"],
                    "outcome_settles_on": m["outcome_settles_on"],
                    "outcome_definition": m["outcome_definition"],
                    "secondary_report_ids": m["secondary_report_ids"],
                    "secondary_settles_on": m["secondary_settles_on"],
                    "secondary_window_days": m["secondary_window_days"],
                    "uncertainty_flags": m["uncertainty_flags"],
                    "active_ad_limit": {
                        "limit_id": lim["limit_id"],
                        "max_spend_usd": lim["max_spend_usd"],
                        "remaining_capacity": lim["remaining_capacity"],
                        "effective_on": lim["effective_on"],
                        "reason": lim["reason"],
                    }
                    if lim
                    else None,
                    "decision_metric_template": format_decision_metric_entry(m),
                }
            )

        return {
            "request": self.request,
            "campaign_brief": {
                "brief_file": self.brief.get("brief_file"),
                "content": self.brief.get("content"),
            },
            "scopes": self.scopes,
            "campaign_ads": formatted_ads,
            "active_ad_limits_all": [
                {
                    "limit_id": l["limit_id"],
                    "scope_id": l["scope_id"],
                    "ad_id": l["ad_id"],
                    "max_spend_usd": l["max_spend_usd"],
                    "remaining_capacity": l["remaining_capacity"],
                    "effective_on": l["effective_on"],
                    "reason": l["reason"],
                }
                for l in active_limits.values()
            ],
            "scheduled_future_ad_limits_after_as_of": [
                {
                    "limit_id": l["limit_id"],
                    "scope_id": l["scope_id"],
                    "ad_id": l["ad_id"],
                    "max_spend_usd": l["max_spend_usd"],
                    "effective_on": l["effective_on"],
                    "reported_on": l["reported_on"],
                    "reason": l["reason"],
                }
                for l in future_limits
            ],
            "pair_metrics": enriched_metrics,
            "default_optimization": copy.deepcopy(self.default_optimization),
            "valid_comparison_ids": list(self.valid_comparison_ids),
            "valid_ab_arms": copy.deepcopy(self.valid_ab_arm_map),
            "available_counts": {
                "ab_test_rows": len(self.ab_rows),
                "video_segment_rows": len(self.video_segs),
                "peer_ads": len(self.peer_info["peer_ads"]),
                "peer_deliveries": len(self.peer_info["peer_deliveries"]),
            },
        }

    def _get_completed_ab_tests(self) -> Dict[str, Any]:
        if not self.ab_rows:
            return {
                "valid_comparison_ids": [],
                "valid_ab_arms": {},
                "ab_tests": [],
            }
        # Ensure all deliveries referenced in ab_rows (even if different scope) are fetched
        all_deliv_ids = sorted({r["delivery_id"] for r in self.ab_rows})
        delivs = self.repo.get_deliveries_by_ids(all_deliv_ids, self.as_of)
        deliv_map = {d["delivery_id"]: d for d in delivs}
        outs = self.repo.get_outcome_reports(all_deliv_ids, self.as_of)
        secs = self.repo.get_secondary_reports(all_deliv_ids, self.as_of)
        return {
            "valid_comparison_ids": list(self.valid_comparison_ids),
            "valid_ab_arms": copy.deepcopy(self.valid_ab_arm_map),
            "ab_tests": analyze_ab_tests(self.ab_rows, deliv_map, outs, secs, self.request),
        }

    def _get_video_segments(self, ad_id: Optional[str] = None) -> Dict[str, Any]:
        deliv_map = {d["delivery_id"]: d for d in self.deliveries}
        segs = format_video_segments(self.video_segs)
        out = []
        for s in segs:
            d = deliv_map.get(s["delivery_id"])
            if ad_id and (d is None or d["ad_id"] != ad_id):
                continue
            s_copy = dict(s)
            if d:
                s_copy["ad_id"] = d["ad_id"]
                s_copy["scope_id"] = d["scope_id"]
            out.append(s_copy)
        return {"video_segments": out}

    def _inspect_creative_asset(
        self,
        ad_id: str,
        timestamps_ms: Optional[List[int]] = None,
        focus_question: str = "",
    ) -> Dict[str, Any]:
        ad = self.ads_by_id.get(ad_id) or self.repo.get_ad_by_id(ad_id)
        if not ad:
            return {"error": f"Ad '{ad_id}' not found."}
        return self.creative.inspect_ad_media(
            ad, target_timestamps_ms=timestamps_ms, focus_question=focus_question
        )

    def _get_peer_benchmarks(self) -> Dict[str, Any]:
        peer_ads = self.peer_info["peer_ads"]
        peer_delivs = self.peer_info["peer_deliveries"]
        if not peer_delivs:
            return {"peer_ads": peer_ads, "peer_metrics": []}
        p_dids = [d["delivery_id"] for d in peer_delivs]
        p_outs = self.repo.get_outcome_reports(p_dids, self.as_of)
        p_secs = self.repo.get_secondary_reports(p_dids, self.as_of)
        p_segs = format_video_segments(self.repo.get_video_segments(p_dids, self.as_of))
        p_metrics = aggregate_scope_ad_metrics(peer_delivs, p_outs, p_secs, self.request)
        return {
            "peer_ads": [
                {
                    "ad_id": a["ad_id"],
                    "brand": a["brand"],
                    "ad_copy": a["ad_copy"],
                    "cta": a["cta"],
                    "media_paths": a["media_paths"],
                }
                for a in peer_ads
            ],
            "peer_scopes": self.peer_info["peer_scopes"],
            "peer_metrics": p_metrics,
            "peer_video_segments": p_segs,
        }

    def _calculate_budget_and_scenarios(self, args: Dict[str, Any]) -> Dict[str, Any]:
        custom_terms = args.get("custom_per_ad_terms") or {}
        if custom_terms:
            by_pair: Dict[tuple[str, str], List[Dict[str, Any]]] = {}
            for d in self.deliveries:
                by_pair.setdefault((d["ad_id"], d["scope_id"]), []).append(d)
            metrics_for_opt = []
            for (aid, _), ds in by_pair.items():
                t = custom_terms.get(aid) or {}
                metrics_for_opt.extend(
                    aggregate_scope_ad_metrics(
                        ds,
                        self.outcomes,
                        self.secondaries,
                        self.request,
                        unit_value_override=t.get("unit_value_usd"),
                        incentive_override=t.get("incentive_cost_usd"),
                    )
                )
        else:
            metrics_for_opt = self.agg_metrics

        res_scenarios = args.get("reservation_projections") or []
        has_allocation_constraints = bool(
            custom_terms
            or args.get("exclusive_full_budget")
            or args.get("excluded_ad_ids")
            or args.get("excluded_scope_ids")
            or res_scenarios
        )

        if has_allocation_constraints:
            opt = optimize_allocations(
                budget_usd=float(self.request["budget_usd"]),
                objective=self.request["objective"],
                scopes=self.scopes,
                candidate_metrics=metrics_for_opt,
                ads_by_id=self.ads_by_id,
                ad_limits=self.ad_limits,
                as_of=self.as_of,
                exclusive_full_budget=bool(args.get("exclusive_full_budget", False)),
                excluded_ad_ids=args.get("excluded_ad_ids"),
                excluded_scope_ids=args.get("excluded_scope_ids"),
            )
        else:
            opt = copy.deepcopy(self._authoritative_optimization)

        proj_out: List[Dict[str, Any]] = []
        if res_scenarios:
            pair_map = {(m["ad_id"], m["scope_id"]): m for m in metrics_for_opt}
            for sc in res_scenarios:
                m = pair_map.get((sc["ad_id"], sc["scope_id"]))
                if not m or m["qualifying_outcomes"] is None:
                    proj_out.append(
                        {
                            "ad_id": sc["ad_id"],
                            "scope_id": sc["scope_id"],
                            "error": "Missing confirmed historical outcomes",
                        }
                    )
                    continue
                proj = calculate_reservation_projection(
                    reservation_price_usd=float(sc["reservation_price_usd"]),
                    hist_spend_usd=float(m["spend_usd"]),
                    hist_outcomes=int(m["qualifying_outcomes"]),
                    contribution_per_outcome_usd=float(sc["contribution_per_outcome_usd"]),
                    incentive_per_outcome_usd=float(sc.get("incentive_per_outcome_usd") or 0.0),
                )
                proj["ad_id"] = sc["ad_id"]
                proj["scope_id"] = sc["scope_id"]
                proj["secondary_meets_limit"] = m["secondary"].get("meets_limit")
                proj_out.append(proj)
            opt = select_reservation_allocation(
                budget_usd=float(self.request["budget_usd"]),
                scopes=self.scopes,
                candidate_metrics=metrics_for_opt,
                ads_by_id=self.ads_by_id,
                ad_limits=self.ad_limits,
                as_of=self.as_of,
                projections=proj_out,
                excluded_ad_ids=args.get("excluded_ad_ids"),
                excluded_scope_ids=args.get("excluded_scope_ids"),
            )

        if has_allocation_constraints:
            self._authoritative_optimization = copy.deepcopy(opt)
            self._authoritative_source = (
                "reservation_projection" if res_scenarios else "custom_optimization"
            )
            self._authoritative_args = copy.deepcopy(args)

        result: Dict[str, Any] = {
            "optimization": opt,
            "recomputed_decision_metrics": [
                format_decision_metric_entry(m) for m in metrics_for_opt
            ],
        }
        if res_scenarios:
            result["reservation_projections"] = proj_out

        tf = args.get("test_feasibility")
        if isinstance(tf, dict) and tf:
            result["test_feasibility"] = evaluate_test_feasibility(
                available_budget_usd=float(
                    tf.get("available_budget_usd", opt["unallocated_budget_usd"])
                ),
                arm_a_cost_usd=float(tf.get("arm_a_cost_usd", 0.0)),
                arm_b_cost_usd=float(tf.get("arm_b_cost_usd", 0.0)),
                one_time_fee_usd=float(tf.get("one_time_fee_usd", 0.0)),
                start_date=tf.get("start_date"),
                delivery_days=tf.get("delivery_days"),
                reporting_window_days=tf.get("reporting_window_days"),
                target_use_date=tf.get("target_use_date"),
                min_per_arm_usd=tf.get("min_per_arm_usd"),
            )
        return result
