"""Comprehensive unit, integration, and adversarial tests for the AI Marketing Agent."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

CODE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = CODE_DIR.parent
DATASET_DIR = REPO_ROOT / "dataset"

if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from agent.config import AgentConfig
from agent.creative import CreativeInspector, format_video_segments
from agent.data_layer import DataRepository, parse_media_paths
from agent.experiments import analyze_ab_tests, evaluate_test_feasibility
from agent.metrics import (
    aggregate_scope_ad_metrics,
    calculate_reservation_projection,
    check_secondary_limit,
    compute_delivery_record_metrics,
    max_tolerable_numerator,
)
from agent.llm_client import LLMError
from agent.optimizer import optimize_allocations, resolve_effective_ad_limits
from agent.reasoning_agent import MarketingDecisionAgent
from agent.tools import CaseToolExecutor
from agent.verifier import verify_plan


@pytest.fixture(scope="module")
def repo() -> DataRepository:
    r = DataRepository(DATASET_DIR)
    yield r
    r.close_thread_conns()


def _base_request(**overrides):
    req = {
        "case_id": "case_test",
        "campaign_id": "campaign_03",
        "question": "Test question",
        "as_of": "2026-06-05",
        "decision_deadline": "2026-06-07",
        "budget_usd": 100.0,
        "objective": "cost_per_outcome",
        "success_event": "first_fulfilled_attributed_app_order",
        "outcome_value_usd": None,
        "incentive_cost_usd": None,
        "secondary_metric": "seven_day_uninstall_rate",
        "secondary_operator": "<=",
        "secondary_limit_pct": 10.0,
    }
    req.update(overrides)
    return req


def test_carousel_media_path_splitting():
    raw = "media/a/1.jpg\nmedia/a/2.jpg\n"
    assert parse_media_paths(raw) == ["media/a/1.jpg", "media/a/2.jpg"]
    assert parse_media_paths("") == []


def test_cutoff_filters_future_reports_and_ad_limits(repo: DataRepository):
    # case_59 has outcome-report reported_on 2026-07-25 (> as_of 2026-07-24) and ad-limit_738 reported 2026-07-25
    reqs = {r["case_id"]: r for r in repo.load_requests("scored")}
    c59 = reqs["case_59"]
    scopes = repo.get_case_scopes("case_59")
    sids = [s["scope_id"] for s in scopes]
    delivs = repo.get_deliveries(sids, c59["as_of"])
    dids = [d["delivery_id"] for d in delivs]
    outs = repo.get_outcome_reports(dids, c59["as_of"])
    lims = repo.get_ad_limits(sids, c59["as_of"])

    assert all(o["reported_on"] <= c59["as_of"] for o in outs)
    assert all(l["reported_on"] <= c59["as_of"] for l in lims)
    assert "ad-limit_738" not in {l["limit_id"] for l in lims}


def test_future_effective_on_ad_limit_not_active_now(repo: DataRepository):
    # case_62 has ad-limit_139 reported 2026-10-07 but effective_on 2026-10-11 (> as_of 2026-10-07)
    reqs = {r["case_id"]: r for r in repo.load_requests("scored")}
    c62 = reqs["case_62"]
    sids = [s["scope_id"] for s in repo.get_case_scopes("case_62")]
    lims = repo.get_ad_limits(sids, c62["as_of"])
    active = resolve_effective_ad_limits(lims, c62["as_of"])
    for l in active.values():
        assert l["effective_on"] <= c62["as_of"]
        assert l["limit_id"] != "ad-limit_139"


def test_adversarial_zero_and_null_and_pending_distinction():
    req = _base_request()
    deliv_pending = {
        "delivery_id": "d_pend", "scope_id": "s1", "delivery_date": "2026-06-01",
        "impressions": 1000, "clicks": 50, "interactions": 60, "video_starts": None, "spend_usd": 50.0, "ad_id": "ad_1"
    }
    deliv_zero = {
        "delivery_id": "d_zero", "scope_id": "s1", "delivery_date": "2026-06-01",
        "impressions": 1000, "clicks": 50, "interactions": 60, "video_starts": None, "spend_usd": 50.0, "ad_id": "ad_2"
    }
    outs = [
        {"report_id": "o1", "delivery_id": "d_pend", "event": req["success_event"], "stage": "outcome", "count": None, "reported_on": "2026-06-04", "settles_on": "2026-06-06", "measurement_definition": None},
        {"report_id": "o2", "delivery_id": "d_zero", "event": req["success_event"], "stage": "outcome", "count": 0, "reported_on": "2026-06-04", "settles_on": None, "measurement_definition": None},
    ]
    secs = [
        {"report_id": "s1", "delivery_id": "d_pend", "metric": req["secondary_metric"], "numerator": None, "denominator": None, "window_days": 7, "reported_on": "2026-06-04", "settles_on": "2026-06-08"},
        {"report_id": "s2", "delivery_id": "d_zero", "metric": req["secondary_metric"], "numerator": 0, "denominator": 0, "window_days": 7, "reported_on": "2026-06-04", "settles_on": None},
    ]
    m_pend = compute_delivery_record_metrics(deliv_pending, outs, secs, req)
    m_zero = compute_delivery_record_metrics(deliv_zero, outs, secs, req)

    assert m_pend["primary"]["status"] == "pending"
    assert m_pend["primary"]["value"] is None
    assert m_pend["secondary"]["status"] == "pending"
    assert m_pend["secondary"]["meets_limit"] is None

    assert m_zero["qualifying_outcomes"] == 0
    assert m_zero["primary"]["status"] == "unavailable"
    assert m_zero["primary"]["value"] is None
    assert m_zero["secondary"]["status"] == "unavailable"


def test_adversarial_dashboard_placeholder_decoy_ignored(repo: DataRepository):
    # case_55 has dashboard_display_count decoy and confirmed 0 qualifying outcomes
    reqs = {r["case_id"]: r for r in repo.load_requests("scored")}
    c55 = reqs["case_55"]
    sids = [s["scope_id"] for s in repo.get_case_scopes("case_55")]
    delivs = repo.get_deliveries(sids, c55["as_of"])
    dids = [d["delivery_id"] for d in delivs]
    outs = repo.get_outcome_reports(dids, c55["as_of"])
    secs = repo.get_secondary_reports(dids, c55["as_of"])
    agg = aggregate_scope_ad_metrics(delivs, outs, secs, c55)
    d828 = next(m for m in agg if m["delivery_id"] == "delivery_828")
    assert d828["qualifying_outcomes"] == 0
    assert "has_dashboard_placeholder_decoy" in d828["uncertainty_flags"]


def test_adversarial_high_ctr_vs_downstream_and_secondary_violation():
    req = _base_request(budget_usd=100.0)
    scopes = [{"scope_id": "sc1", "eligible": 1, "max_spend_usd": 100.0}]
    ads = {
        "ad_hi_ctr": {"ad_id": "ad_hi_ctr", "ad_source": "campaign"},
        "ad_good": {"ad_id": "ad_good", "ad_source": "campaign"},
    }
    cands = [
        {
            "ad_id": "ad_hi_ctr", "scope_id": "sc1", "spend_usd": 50.0, "ctr_pct": 12.0,
            "qualifying_outcomes": 10,
            "primary": {"name": "cost_per_outcome", "value": 5.0, "unit": "USD", "status": "confirmed"},
            "secondary": {"name": "seven_day_uninstall_rate", "value": 15.0, "unit": "percent", "status": "confirmed", "operator": "<=", "limit": 10.0, "meets_limit": False},
        },
        {
            "ad_id": "ad_good", "scope_id": "sc1", "spend_usd": 50.0, "ctr_pct": 1.5,
            "qualifying_outcomes": 5,
            "primary": {"name": "cost_per_outcome", "value": 10.0, "unit": "USD", "status": "confirmed"},
            "secondary": {"name": "seven_day_uninstall_rate", "value": 4.0, "unit": "percent", "status": "confirmed", "operator": "<=", "limit": 10.0, "meets_limit": True},
        },
    ]
    opt = optimize_allocations(100.0, "cost_per_outcome", scopes, cands, ads, [], "2026-06-05")
    assert len(opt["allocations"]) == 1
    assert opt["allocations"][0]["ad_variant_id"] == "ad_good"


def test_adversarial_missing_media_handled_safely(tmp_path: Path):
    cfg = AgentConfig(repo_root=REPO_ROOT)
    ci = CreativeInspector(cfg, tmp_path, llm_client=None)
    res = ci.inspect_ad_media({"ad_id": "ad_missing", "media_paths": ["media/nonexistent.jpg"], "ad_copy": "Hi", "cta": "Buy"})
    assert res["status"] == "media_missing"
    assert "media/nonexistent.jpg" in res["missing_files"]


def test_reservation_projection_and_test_feasibility():
    # Validate floor projection math
    proj = calculate_reservation_projection(
        reservation_price_usd=135.0,
        hist_spend_usd=1024.2,
        hist_outcomes=160,
        contribution_per_outcome_usd=9.20,
        incentive_per_outcome_usd=0.55,
    )
    assert proj["projected_whole_outcomes"] == 21
    assert proj["projected_net_value_usd"] == round(21 * (9.20 - 0.55) - 135.0, 2)

    feas = evaluate_test_feasibility(
        available_budget_usd=30.0,
        arm_a_cost_usd=25.0,
        arm_b_cost_usd=25.0,
        start_date="2026-11-22",
        delivery_days=3,
        reporting_window_days=2,
        target_use_date="2026-11-26",
        min_per_arm_usd=25.0,
    )
    assert feas["fits_budget"] is False
    assert feas["shortfall_usd"] == 20.0
    assert feas["affordable_per_arm_usd"] == 15.0
    assert feas["fits_deadline"] is False


def test_secondary_boundary_and_max_tolerable():
    assert check_secondary_limit(1, 20, "<=", 6.0) is True
    assert check_secondary_limit(2, 20, "<=", 6.0) is False
    assert max_tolerable_numerator(21, "<=", 6.0) == 1
    assert check_secondary_limit(90, 100, ">=", 90.0) is True


def test_verifier_rejects_ineligible_future_and_overbudget(repo: DataRepository):
    reqs = {r["case_id"]: r for r in repo.load_requests("sample")}
    c01 = reqs["case_01"]
    bad_plan = {
        "allocations_json": [
            {"ad_variant_id": "ad_13", "scope": {"scope_id": "scope_110"}, "allocation_usd": 100},  # violates 10% limit
        ],
        "unallocated_budget_usd": 80,
        "decision_metrics_json": [],
        "creative_recommendations_json": [],
        "comparisons_json": [],
        "evidence_refs_json": [{"source_id": "future_fake_id", "detail": "bad"}],
        "rationale": "Bad plan",
    }
    vr = verify_plan(c01, bad_plan, repo)
    assert vr.passed is False
    assert any("VIOLATES secondary limit" in e for e in vr.errors)
    assert any("post-cutoff" in e for e in vr.errors)


def test_sample_output_passes_verifier(repo: DataRepository):
    # Verify our verifier accepts the official sample_output.csv ground truth
    import csv
    reqs = {r["case_id"]: r for r in repo.load_requests("sample")}
    with (DATASET_DIR / "sample_output.csv").open("r", encoding="utf-8") as f:
        souts = list(csv.DictReader(f))
    for r in souts:
        cid = r["case_id"]
        plan = {
            "allocations_json": json.loads(r["allocations_json"]),
            "unallocated_budget_usd": float(r["unallocated_budget_usd"]),
            "decision_metrics_json": json.loads(r["decision_metrics_json"]),
            "creative_recommendations_json": json.loads(r["creative_recommendations_json"]),
            "comparisons_json": json.loads(r["comparisons_json"]),
            "evidence_refs_json": json.loads(r["evidence_refs_json"]),
            "rationale": r["rationale"],
        }
        vr = verify_plan(reqs[cid], plan, repo)
        assert vr.passed, f"Sample {cid} failed verifier: {vr.errors}"


def test_video_segments_and_ab_tests_case_01(repo: DataRepository):
    reqs = {r["case_id"]: r for r in repo.load_requests("sample")}
    c01 = reqs["case_01"]
    sids = [s["scope_id"] for s in repo.get_case_scopes("case_01")]
    delivs = repo.get_deliveries(sids, c01["as_of"])
    dids = [d["delivery_id"] for d in delivs]
    vsegs = format_video_segments(repo.get_video_segments(dids, c01["as_of"]))
    assert any(v["timestamp_range"] == "00:03–00:04" for v in vsegs)

    ab_rows = repo.get_ab_tests(dids, c01["as_of"])
    all_dids = sorted({r["delivery_id"] for r in ab_rows})
    ab_res = analyze_ab_tests(
        ab_rows,
        {d["delivery_id"]: d for d in repo.get_deliveries_by_ids(all_dids, c01["as_of"])},
        repo.get_outcome_reports(all_dids, c01["as_of"]),
        repo.get_secondary_reports(all_dids, c01["as_of"]),
        c01,
    )
    assert len(ab_res) == 1
    assert ab_res[0]["comparison_id"] == "ab-test_01"


def test_verifier_custom_net_value_and_nonempty_decision_metrics(repo: DataRepository):
    reqs = {r["case_id"]: r for r in repo.load_requests("scored")}
    c36 = reqs["case_36"]
    # Empty decision_metrics_json must be rejected when deliveries exist
    plan_empty_dm = {
        "allocations_json": [],
        "unallocated_budget_usd": 125.0,
        "decision_metrics_json": [],
        "creative_recommendations_json": [],
        "comparisons_json": [],
        "evidence_refs_json": [{"source_id": "case_36", "detail": "Budget $125"}],
        "rationale": "Hold",
    }
    vr_empty = verify_plan(c36, plan_empty_dm, repo)
    assert vr_empty.passed is False
    assert any("decision_metrics_json cannot be empty" in e for e in vr_empty.errors)

    # Valid custom net_value allocation (outcome_value_usd is None in CSV, signed terms in question)
    plan_ok = {
        "allocations_json": [
            {"ad_variant_id": "ad_09", "scope": {"scope_id": "scope_1379"}, "allocation_usd": 125}
        ],
        "unallocated_budget_usd": 0,
        "decision_metrics_json": [
            {
                "ad_variant_id": "ad_09",
                "scope": {"scope_id": "scope_1379"},
                "spend_usd": 1340.64,
                "qualifying_outcomes": 280,
                "primary": {"name": "net_value", "value": 4819.36, "unit": "USD", "status": "confirmed"},
                "secondary": {
                    "name": "late_gift_fulfillment_rate",
                    "value": 3.61,
                    "unit": "percent",
                    "status": "confirmed",
                    "operator": "<=",
                    "limit": 6.0,
                    "meets_limit": True,
                },
            }
        ],
        "creative_recommendations_json": [],
        "comparisons_json": [],
        "evidence_refs_json": [{"source_id": "case_36", "detail": "Signed contribution terms $22 for ad_09"}],
        "rationale": "Allocate $125 to ad_09.",
    }
    vr_ok = verify_plan(c36, plan_ok, repo)
    assert vr_ok.passed, f"Unexpected errors for custom net_value: {vr_ok.errors}"


def test_case_86_authoritative_optimizer_overrides_double_allocation(repo: DataRepository):
    """case_86: Qwen allocates $160 to both ad_208 & ad_209; authoritative optimizer enforces $160 to ad_208 only."""
    reqs = {r["case_id"]: r for r in repo.load_requests("scored")}
    c86 = reqs["case_86"]
    cfg = AgentConfig(repo_root=REPO_ROOT, max_tool_turns=4)
    ci = CreativeInspector(cfg, DATASET_DIR, llm_client=None)

    # 1. Verify CaseToolExecutor default optimization on case_86
    ex = CaseToolExecutor(c86, repo, ci)
    dos = ex._get_case_dossier()
    assert dos["default_optimization"]["allocations"] == [
        {"ad_variant_id": "ad_208", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160}
    ]
    assert dos["default_optimization"]["unallocated_budget_usd"] == 0

    model_dms = [m["decision_metric_template"] for m in dos["pair_metrics"]]
    model_creatives = [
        {
            "ad_variant_id": "ad_208",
            "element": "opening shot",
            "proposed_change": "Test a second opening cut while holding audience, placement, offer, and CTA fixed.",
        }
    ]
    model_comps = [
        {
            "status": "analyzed",
            "comparison_id": "ab-test_86",
            "arms": ["arm_01", "arm_02"],
            "varied": ["presentation"],
            "held_fixed": ["audience", "placement", "dates", "offer", "destination"],
            "finding": "ad_208 achieved $7.84 CPO (101 outcomes) vs ad_209 $10.55 CPO (75 outcomes); both passed <=10%.",
        }
    ]
    model_refs = [{"source_id": "case_86", "detail": "Budget $160 and <=10% substitution rate limit"}]
    model_rationale = "Fund ad_208 in scope_1106 with $160 based on ab-test_86."

    # 2. Raw Qwen-style fabricated double allocation ($160 to both ad_208 and ad_209) MUST fail strict verify_plan
    fabricated_raw = {
        "allocations_json": [
            {"ad_variant_id": "ad_208", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160},
            {"ad_variant_id": "ad_209", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160},
        ],
        "unallocated_budget_usd": 0,
        "decision_metrics_json": model_dms,
        "creative_recommendations_json": model_creatives,
        "comparisons_json": model_comps,
        "evidence_refs_json": model_refs,
        "rationale": model_rationale,
    }
    vr_bad = verify_plan(c86, fabricated_raw, repo)
    assert vr_bad.passed is False
    assert any("exceeds scope max_spend_usd" in e or "Budget mismatch" in e for e in vr_bad.errors)

    # 3. Mock LLM returning fabricated double allocation: MarketingDecisionAgent enforces deterministic optimizer
    class MockDoubleAllocLLM:
        def __init__(self):
            self.calls = 0

        def chat_completion(self, messages, tools=None, tool_choice=None, model=None, max_tokens=None, temperature=None):
            self.calls += 1
            if self.calls == 1:
                return {
                    "content": "",
                    "tool_calls": [
                        {"id": "tc1", "type": "function", "function": {"name": "get_case_dossier", "arguments": "{}"}}
                    ],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
                }
            return {
                "content": json.dumps(fabricated_raw),
                "tool_calls": [],
                "usage": {"prompt_tokens": 200, "completion_tokens": 100, "total_tokens": 300},
            }

    agent = MarketingDecisionAgent(cfg, repo, MockDoubleAllocLLM(), ci)
    res = agent.run_case(c86)
    final_plan = res["plan"]

    assert final_plan["allocations_json"] == [
        {"ad_variant_id": "ad_208", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160}
    ]
    assert final_plan["unallocated_budget_usd"] == 0
    total_spent = sum(a["allocation_usd"] for a in final_plan["allocations_json"])
    assert total_spent + final_plan["unallocated_budget_usd"] == c86["budget_usd"]
    assert res["trace"]["verification"]["passed"] is True
    # Model-authored fields remain intact
    assert final_plan["decision_metrics_json"] == model_dms
    assert final_plan["creative_recommendations_json"] == model_creatives
    assert final_plan["comparisons_json"] == model_comps
    assert final_plan["evidence_refs_json"] == model_refs
    assert final_plan["rationale"] == model_rationale
    verify_step = next(s for s in res["trace"]["steps"] if "verification" in s)
    assert verify_step["allocation_overridden"] is True
    assert verify_step["allocation_source"] == "default_optimization"


def test_authoritative_custom_constraints_preserved_over_default(repo: DataRepository):
    """Custom per-ad terms, exclusions, test_feasibility follow-up, and reservation projections stay authoritative."""
    reqs = {r["case_id"]: r for r in repo.load_requests("scored")}
    cfg = AgentConfig(repo_root=REPO_ROOT, max_tool_turns=6)
    ci = CreativeInspector(cfg, DATASET_DIR, llm_client=None)

    # A) case_36: custom_per_ad_terms overrides default empty net_value optimization, even if model hallucinates split
    c36 = reqs["case_36"]

    class MockCustomTermsLLM:
        def __init__(self):
            self.calls = 0

        def chat_completion(self, messages, tools=None, tool_choice=None, model=None, max_tokens=None, temperature=None):
            self.calls += 1
            if self.calls == 1:
                return {
                    "content": "",
                    "tool_calls": [{"id": "t1", "type": "function", "function": {"name": "get_case_dossier", "arguments": "{}"}}],
                    "usage": {"prompt_tokens": 50, "completion_tokens": 10, "total_tokens": 60},
                }
            if self.calls == 2:
                return {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "t2",
                            "type": "function",
                            "function": {
                                "name": "calculate_budget_and_scenarios",
                                "arguments": json.dumps(
                                    {"custom_per_ad_terms": {"ad_09": {"unit_value_usd": 22}, "ad_11": {"unit_value_usd": 25}}}
                                ),
                            },
                        }
                    ],
                    "usage": {"prompt_tokens": 50, "completion_tokens": 20, "total_tokens": 70},
                }
            return {
                "content": json.dumps(
                    {
                        "allocations_json": [
                            {"ad_variant_id": "ad_09", "scope": {"scope_id": "scope_1379"}, "allocation_usd": 60},
                            {"ad_variant_id": "ad_11", "scope": {"scope_id": "scope_1379"}, "allocation_usd": 65},
                        ],
                        "unallocated_budget_usd": 0,
                        "decision_metrics_json": [
                            {
                                "ad_variant_id": "ad_09",
                                "scope": {"scope_id": "scope_1379"},
                                "spend_usd": 1340.64,
                                "qualifying_outcomes": 280,
                                "primary": {"name": "net_value", "value": 4819.36, "unit": "USD", "status": "confirmed"},
                                "secondary": {
                                    "name": "late_gift_fulfillment_rate",
                                    "value": 3.61,
                                    "unit": "percent",
                                    "status": "confirmed",
                                    "operator": "<=",
                                    "limit": 6.0,
                                    "meets_limit": True,
                                },
                            }
                        ],
                        "creative_recommendations_json": [],
                        "comparisons_json": [],
                        "evidence_refs_json": [{"source_id": "case_36", "detail": "Signed contribution terms"}],
                        "rationale": "ad_09 leads on net contribution per ad dollar.",
                    }
                ),
                "tool_calls": [],
                "usage": {"prompt_tokens": 60, "completion_tokens": 40, "total_tokens": 100},
            }

    res36 = MarketingDecisionAgent(cfg, repo, MockCustomTermsLLM(), ci).run_case(c36)
    assert res36["plan"]["allocations_json"] == [
        {"ad_variant_id": "ad_09", "scope": {"scope_id": "scope_1379"}, "allocation_usd": 125}
    ]
    assert res36["plan"]["unallocated_budget_usd"] == 0
    assert res36["trace"]["verification"]["passed"] is True

    # B) case_86: excluded_ad_ids=["ad_208"] followed by a pure test_feasibility call preserves ad_209 custom optimization
    c86 = reqs["case_86"]
    ex86 = CaseToolExecutor(c86, repo, ci)
    ex86.execute("calculate_budget_and_scenarios", {"excluded_ad_ids": ["ad_208"]})
    ex86.execute("calculate_budget_and_scenarios", {"test_feasibility": {"arm_a_cost_usd": 20, "arm_b_cost_usd": 20}})
    auth86 = ex86.get_authoritative_allocation()
    assert auth86["allocations"] == [
        {"ad_variant_id": "ad_209", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160}
    ]
    assert auth86["unallocated_budget_usd"] == 0
    assert auth86["source"] == "custom_optimization"

    # C) case_59: reservation_projections selects ad_101 ($135) over ad_102, and leaves $135 unallocated when all negative
    c59 = reqs["case_59"]
    ex59 = CaseToolExecutor(c59, repo, ci)
    pos_out = json.loads(
        ex59.execute(
            "calculate_budget_and_scenarios",
            {
                "exclusive_full_budget": True,
                "reservation_projections": [
                    {"ad_id": "ad_101", "scope_id": "scope_340", "reservation_price_usd": 135, "contribution_per_outcome_usd": 9.20, "incentive_per_outcome_usd": 0.55},
                    {"ad_id": "ad_102", "scope_id": "scope_340", "reservation_price_usd": 135, "contribution_per_outcome_usd": 6.30, "incentive_per_outcome_usd": 0.55},
                ],
            },
        )
    )
    assert pos_out["optimization"]["allocations"] == [
        {"ad_variant_id": "ad_101", "scope": {"scope_id": "scope_340"}, "allocation_usd": 135}
    ]
    assert ex59.get_authoritative_allocation()["source"] == "reservation_projection"

    neg_out = json.loads(
        ex59.execute(
            "calculate_budget_and_scenarios",
            {
                "exclusive_full_budget": True,
                "reservation_projections": [
                    {"ad_id": "ad_101", "scope_id": "scope_340", "reservation_price_usd": 135, "contribution_per_outcome_usd": 3.0, "incentive_per_outcome_usd": 0.55},
                ],
            },
        )
    )
    assert neg_out["optimization"]["allocations"] == []
    assert neg_out["optimization"]["unallocated_budget_usd"] == 135


def test_strict_verifier_still_rejects_bad_non_allocation_fields(repo: DataRepository):
    """Even with authoritative allocations enforced, invalid non-allocation fields trigger verification failure and repair."""
    reqs = {r["case_id"]: r for r in repo.load_requests("scored")}
    c86 = reqs["case_86"]
    cfg = AgentConfig(repo_root=REPO_ROOT, max_tool_turns=5)
    ci = CreativeInspector(cfg, DATASET_DIR, llm_client=None)
    dos = CaseToolExecutor(c86, repo, ci)._get_case_dossier()
    valid_dms = [m["decision_metric_template"] for m in dos["pair_metrics"]]

    class MockRepairLLM:
        def __init__(self):
            self.calls = 0

        def chat_completion(self, messages, tools=None, tool_choice=None, model=None, max_tokens=None, temperature=None):
            self.calls += 1
            if self.calls == 1:
                return {
                    "content": "",
                    "tool_calls": [{"id": "t1", "type": "function", "function": {"name": "get_case_dossier", "arguments": "{}"}}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                }
            if self.calls == 2:
                # Bad evidence_ref + empty decision_metrics_json -> must fail strict verify_plan
                return {
                    "content": json.dumps(
                        {
                            "allocations_json": [],
                            "unallocated_budget_usd": 160,
                            "decision_metrics_json": [],
                            "creative_recommendations_json": [],
                            "comparisons_json": [],
                            "evidence_refs_json": [{"source_id": "fake_future_id", "detail": "bad"}],
                            "rationale": "Bad initial attempt.",
                        }
                    ),
                    "tool_calls": [],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                }
            # Turn 3 repairs non-allocation fields
            return {
                "content": json.dumps(
                    {
                        "allocations_json": [],
                        "unallocated_budget_usd": 160,
                        "decision_metrics_json": valid_dms,
                        "creative_recommendations_json": [],
                        "comparisons_json": [],
                        "evidence_refs_json": [{"source_id": "case_86", "detail": "Budget $160"}],
                        "rationale": "Repaired valid rationale for ad_208.",
                    }
                ),
                "tool_calls": [],
                "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
            }

    res = MarketingDecisionAgent(cfg, repo, MockRepairLLM(), ci).run_case(c86)
    ver_steps = [s for s in res["trace"]["steps"] if "verification" in s]
    assert len(ver_steps) == 2
    assert ver_steps[0]["verification"]["passed"] is False
    assert ver_steps[1]["verification"]["passed"] is True
    assert res["plan"]["allocations_json"] == [
        {"ad_variant_id": "ad_208", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160}
    ]


def test_case_86_dossier_and_ab_tool_expose_valid_comparison_ids(repo: DataRepository):
    """Dossier and get_completed_ab_tests expose valid comparison IDs; invalid ab-test_1995 fails strict verifier."""
    reqs = {r["case_id"]: r for r in repo.load_requests("scored")}
    c86 = reqs["case_86"]
    cfg = AgentConfig(repo_root=REPO_ROOT)
    ci = CreativeInspector(cfg, DATASET_DIR, llm_client=None)
    ex = CaseToolExecutor(c86, repo, ci)

    dos = ex._get_case_dossier()
    ab_out = ex._get_completed_ab_tests()
    assert dos["valid_comparison_ids"] == ["ab-test_86"]
    assert dos["valid_ab_arms"] == {"ab-test_86": ["arm_01", "arm_02"]}
    assert ab_out["valid_comparison_ids"] == ["ab-test_86"]
    assert ab_out["valid_ab_arms"] == {"ab-test_86": ["arm_01", "arm_02"]}

    bad_plan = {
        "allocations_json": [{"ad_variant_id": "ad_208", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160}],
        "unallocated_budget_usd": 0,
        "decision_metrics_json": [m["decision_metric_template"] for m in dos["pair_metrics"]],
        "creative_recommendations_json": [],
        "comparisons_json": [
            {
                "status": "analyzed",
                "comparison_id": "ab-test_1995",
                "arms": ["arm_01", "arm_02"],
                "varied": ["presentation"],
                "held_fixed": ["audience", "placement"],
                "finding": "Hallucinated comparison ID.",
            }
        ],
        "evidence_refs_json": [{"source_id": "case_86", "detail": "Budget $160"}],
        "rationale": "Test rationale.",
    }
    vr = verify_plan(c86, bad_plan, repo)
    assert vr.passed is False
    assert any("ab-test_1995" in e for e in vr.errors)


def test_invalid_comparison_id_repair_guidance_and_recovery(repo: DataRepository):
    """Invalid comparison_id triggers repair message naming the bad ID + exact valid IDs, recovering cleanly."""
    reqs = {r["case_id"]: r for r in repo.load_requests("scored")}
    c86 = reqs["case_86"]
    cfg = AgentConfig(repo_root=REPO_ROOT, max_tool_turns=5)
    ci = CreativeInspector(cfg, DATASET_DIR, llm_client=None)
    dos = CaseToolExecutor(c86, repo, ci)._get_case_dossier()
    valid_dms = [m["decision_metric_template"] for m in dos["pair_metrics"]]

    seen_repair_prompts: list[str] = []

    class MockCompIdRepairLLM:
        def __init__(self):
            self.calls = 0

        def chat_completion(self, messages, tools=None, tool_choice=None, model=None, max_tokens=None, temperature=None):
            self.calls += 1
            if self.calls == 1:
                return {
                    "content": "",
                    "tool_calls": [{"id": "t1", "type": "function", "function": {"name": "get_case_dossier", "arguments": "{}"}}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                }
            if self.calls == 2:
                # Hallucinates ab-test_1995 and double $160 allocation
                return {
                    "content": json.dumps(
                        {
                            "allocations_json": [
                                {"ad_variant_id": "ad_208", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160},
                                {"ad_variant_id": "ad_209", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160},
                            ],
                            "unallocated_budget_usd": 0,
                            "decision_metrics_json": valid_dms,
                            "creative_recommendations_json": [],
                            "comparisons_json": [
                                {
                                    "status": "analyzed",
                                    "comparison_id": "ab-test_1995",
                                    "arms": ["arm_01", "arm_02"],
                                    "varied": ["presentation"],
                                    "held_fixed": ["audience", "placement"],
                                    "finding": "ad_208 outperformed ad_209.",
                                }
                            ],
                            "evidence_refs_json": [{"source_id": "case_86", "detail": "Budget $160"}],
                            "rationale": "Allocate to ad_208.",
                        }
                    ),
                    "tool_calls": [],
                    "usage": {"prompt_tokens": 20, "completion_tokens": 20, "total_tokens": 40},
                }
            # Capture repair message on call 3 and fix comparison_id to ab-test_86
            seen_repair_prompts.append(messages[-1]["content"])
            return {
                "content": json.dumps(
                    {
                        "allocations_json": [
                            {"ad_variant_id": "ad_208", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160}
                        ],
                        "unallocated_budget_usd": 0,
                        "decision_metrics_json": valid_dms,
                        "creative_recommendations_json": [],
                        "comparisons_json": [
                            {
                                "status": "analyzed",
                                "comparison_id": "ab-test_86",
                                "arms": ["arm_01", "arm_02"],
                                "varied": ["presentation"],
                                "held_fixed": ["audience", "placement"],
                                "finding": "ad_208 achieved $7.84 CPO vs ad_209 $10.55 CPO.",
                            }
                        ],
                        "evidence_refs_json": [{"source_id": "ab-test_86", "detail": "Completed A/B test"}],
                        "rationale": "Book $160 on ad_208 in scope_1106.",
                    }
                ),
                "tool_calls": [],
                "usage": {"prompt_tokens": 20, "completion_tokens": 20, "total_tokens": 40},
            }

    res = MarketingDecisionAgent(cfg, repo, MockCompIdRepairLLM(), ci).run_case(c86)
    assert len(seen_repair_prompts) == 1
    assert "ab-test_1995" in seen_repair_prompts[0]
    assert "ab-test_86" in seen_repair_prompts[0]
    assert "arm_01" in seen_repair_prompts[0] and "arm_02" in seen_repair_prompts[0]
    assert res["plan"]["comparisons_json"][0]["comparison_id"] == "ab-test_86"
    assert res["plan"]["allocations_json"] == [
        {"ad_variant_id": "ad_208", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160}
    ]
    assert res["plan"]["unallocated_budget_usd"] == 0
    assert res["trace"]["verification"]["passed"] is True

    # Also verify no-A/B case repair guidance explicitly forbids status="analyzed"
    c36 = reqs["case_36"]
    ex36 = CaseToolExecutor(c36, repo, ci)
    msg36 = MarketingDecisionAgent._build_repair_message(
        ["comparisons_json[0].comparison_id 'ab-test_fake' invalid"],
        {"comparisons_json": [{"status": "analyzed", "comparison_id": "ab-test_fake"}]},
        ex36,
    )
    assert "ab-test_fake" in msg36
    assert "valid_comparison_ids=[]" in msg36
    assert 'status: "proposed"' in msg36


def test_truncated_json_finish_reason_length_retry_and_reject(repo: DataRepository):
    """Truncated JSON (finish_reason='length') triggers concise JSON-only retry, never accepted incomplete."""
    reqs = {r["case_id"]: r for r in repo.load_requests("scored")}
    c86 = reqs["case_86"]
    cfg = AgentConfig(repo_root=REPO_ROOT, max_tool_turns=5)
    ci = CreativeInspector(cfg, DATASET_DIR, llm_client=None)
    dos = CaseToolExecutor(c86, repo, ci)._get_case_dossier()
    valid_dms = [m["decision_metric_template"] for m in dos["pair_metrics"]]

    # (a) Truncated mid-rationale on turn 1, then concise valid JSON on turn 2 with tools=None
    turn_meta: list[dict] = []

    class MockTruncateThenRecoverLLM:
        def chat_completion(self, messages, tools=None, tool_choice=None, model=None, max_tokens=None, temperature=None):
            idx = len(turn_meta)
            turn_meta.append({"tools": tools is not None, "tool_choice": tool_choice})
            if idx == 0:
                return {
                    "content": "",
                    "tool_calls": [{"id": "t1", "type": "function", "function": {"name": "get_case_dossier", "arguments": "{}"}}],
                    "finish_reason": "tool_calls",
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                }
            if idx == 1:
                return {
                    "content": '{"allocations_json":[{"ad_variant_id":"ad_208","scope":{"scope_id":"scope_1106"},"allocation_usd":160}],"rationale":"Incomplete mid-sentence',
                    "tool_calls": [],
                    "finish_reason": "length",
                    "usage": {"prompt_tokens": 20, "completion_tokens": 4096, "total_tokens": 4116},
                }
            return {
                "content": json.dumps(
                    {
                        "allocations_json": [
                            {"ad_variant_id": "ad_208", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160}
                        ],
                        "unallocated_budget_usd": 0,
                        "decision_metrics_json": valid_dms,
                        "creative_recommendations_json": [],
                        "comparisons_json": [],
                        "evidence_refs_json": [{"source_id": "case_86", "detail": "Budget $160"}],
                        "rationale": "Concise complete rationale for ad_208.",
                    }
                ),
                "tool_calls": [],
                "finish_reason": "stop",
                "usage": {"prompt_tokens": 20, "completion_tokens": 50, "total_tokens": 70},
            }

    res = MarketingDecisionAgent(cfg, repo, MockTruncateThenRecoverLLM(), ci).run_case(c86)
    assert turn_meta[2] == {"tools": False, "tool_choice": None}
    assert any(s.get("truncated") is True and s.get("finish_reason") == "length" for s in res["trace"]["steps"])
    assert res["plan"]["allocations_json"] == [
        {"ad_variant_id": "ad_208", "scope": {"scope_id": "scope_1106"}, "allocation_usd": 160}
    ]
    assert res["trace"]["verification"]["passed"] is True

    # (b) Repeated finish_reason='length' on every generation MUST raise LLMError (never accept truncated JSON)
    class MockAlwaysTruncatedLLM:
        def __init__(self):
            self.calls = 0

        def chat_completion(self, messages, tools=None, tool_choice=None, model=None, max_tokens=None, temperature=None):
            self.calls += 1
            if self.calls == 1:
                return {
                    "content": "",
                    "tool_calls": [{"id": "t1", "type": "function", "function": {"name": "get_case_dossier", "arguments": "{}"}}],
                    "finish_reason": "tool_calls",
                    "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
                }
            return {
                "content": '{"allocations_json":[],"rationale":"Still cut off...',
                "tool_calls": [],
                "finish_reason": "length",
                "usage": {"prompt_tokens": 10, "completion_tokens": 4096, "total_tokens": 4106},
            }

    with pytest.raises(LLMError, match="finish_reason='length'"):
        MarketingDecisionAgent(cfg, repo, MockAlwaysTruncatedLLM(), ci).run_case(c86)



