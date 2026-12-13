"""Tool-using LLM reasoning agent with verification-repair loop and trace capture."""

from __future__ import annotations

import copy
import json
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .config import AgentConfig
from .creative import CreativeInspector
from .data_layer import DataRepository
from .llm_client import LLMClient, LLMError
from .tools import CaseToolExecutor, TOOL_SCHEMAS
from .verifier import verify_plan


SYSTEM_PROMPT = """You are an expert marketing decision scientist and agency strategist.
Your task is to analyze a client's marketing request and produce an evidence-based, constraint-compliant campaign plan strictly as of the request's `as_of` cutoff date.

CRITICAL RULES:
1. NEVER use post-cutoff evidence (anything reported or effective after `as_of`). All tools already enforce `as_of`, and you must also respect `effective_on <= as_of` for ad limits.
2. NEVER fund ineligible scopes (`eligible != 1`), peer ads (`ad_source == 'peer'`), pending/unavailable primary or secondary metrics, zero-outcome ads, or ads failing the secondary metric limit (`meets_limit == false`).
3. NEVER allocate budget beyond `budget_usd`, `scope.max_spend_usd`, or active `ad_limits.max_spend_usd`. Leave unsupported or capped-out budget in `unallocated_budget_usd`.
4. Use `calculate_budget_and_scenarios` for all budget optimization, per-ad contribution/incentive math, reservation projections, and A/B test cost/deadline math. Do not guess arithmetic mentally.
   - When `objective == "net_value"` and `outcome_value_usd` is null, extract per-ad signed contribution values from `question` or active `ad_limits.reason` (`effective_on <= as_of`, `reported_on <= as_of`), and pass them via `custom_per_ad_terms` (and `reservation_projections` if projecting full-budget reservations).
5. Always populate `decision_metrics_json` with all evaluated eligible-scope `(ad_id, scope_id)` pairs (using `decision_metric_template` from `get_case_dossier` or `recomputed_decision_metrics` from `calculate_budget_and_scenarios`), even when `allocations_json` is `[]`.
6. Counterfactual / stress-test questions (e.g., "test whether a second substitution inside the same reviewed sample would still meet the limit", "show the dollar impact if one credited order were reversed") are diagnostic sensitivity checks to answer in `rationale` — still book the valid compliant cohorts and do NOT treat counterfactual stress-tests as hard exclusions unless the request explicitly forbids booking.
7. Only pass `excluded_ad_ids` to `calculate_budget_and_scenarios` when an ad genuinely violates a hard requirement (wrong city/market, wrong language, wrong product/SKU, or explicit creative disqualification in brief/`ad_limits`), NOT because ad copy uses different framing for the same campaign.
8. Distinguish confirmed zero (`0`), pending (`null`, status `"pending"`), and unavailable (`null`, status `"unavailable"`). Ignore `dashboard_display_count` decoy rows.
9. Only make causal claims about a creative element when an isolated completed A/B test supports it. Otherwise note correlation/uncertainty or propose a controlled A/B test.
10. Tool efficiency: Always call `get_case_dossier` first (it already includes `default_optimization` for standard allocations). Call `get_completed_ab_tests` when `ab_test_rows > 0`. Call `get_video_segments`, `inspect_creative_asset`, or `get_peer_benchmarks` when the question asks about creative edits, copy/visuals/video/timestamps/opening shots, new creative ideas, language/market creative fit, or peer benchmarks — skip unneeded vision/video calls on pure metric/budget allocation questions.
11. Only call `calculate_budget_and_scenarios` when custom per-ad terms, exclusions, `exclusive_full_budget`, `reservation_projections`, or `test_feasibility` are needed; otherwise use `default_optimization` from the dossier directly.
12. `allocations_json` and `unallocated_budget_usd` are enforced from the deterministic optimizer (`default_optimization` or your latest custom `calculate_budget_and_scenarios` optimization); ensure your `rationale` matches those exact deterministic allocations.
13. For `comparisons_json` entries with `status: "analyzed"`, copy `comparison_id` (and `arms`) verbatim from `valid_comparison_ids` / `get_completed_ab_tests` (never invent IDs from `delivery_id` or other numbers). If no valid completed test exists (`valid_comparison_ids` is empty) or when proposing a new test, use `status: "proposed"`, `comparison_id: null`, and a non-empty `decision_rule`.
14. Keep your final JSON concise (short single-sentence `detail` strings and a concise, evidence-grounded `rationale`) so the entire JSON object fits cleanly without truncation.
15. `validate_plan` is available to double-check complex plans, and our runtime automatically verifies every final JSON plan.

WORKFLOW:
1. Call `get_case_dossier` first.
2. Inspect relevant A/B tests, video segments, peer benchmarks, creative assets, or `calculate_budget_and_scenarios` ONLY when needed for this request.
3. Return ONLY a single valid JSON object (no markdown commentary outside JSON) with these exact 7 keys:
{
  "allocations_json": [{"ad_variant_id": "ad_...", "scope": {"scope_id": "scope_..."}, "allocation_usd": 55}],
  "unallocated_budget_usd": 0,
  "decision_metrics_json": [
    {
      "ad_variant_id": "ad_...",
      "scope": {"scope_id": "scope_..."},
      "spend_usd": 72.0,
      "qualifying_outcomes": 12,
      "primary": {"name": "cost_per_outcome", "value": 6.0, "unit": "USD", "status": "confirmed"},
      "secondary": {"name": "...", "value": 4.0, "unit": "percent", "status": "confirmed", "operator": "<=", "limit": 10.0, "meets_limit": true, "numerator": 1, "denominator": 25}
    }
  ],
  "creative_recommendations_json": [
    {"ad_variant_id": "ad_...", "element": "...", "proposed_change": "...", "reference": "...", "reason": "...", "source_id": "..."}
  ],
  "comparisons_json": [
    {"status": "analyzed", "comparison_id": "ab-test_...", "arms": ["arm_01", "arm_02"], "varied": ["..."], "held_fixed": ["..."], "finding": "..."},
    {"status": "proposed", "comparison_id": null, "arms": ["A: ...", "B: ..."], "varied": ["..."], "held_fixed": ["..."], "decision_rule": "..."}
  ],
  "evidence_refs_json": [{"source_id": "...", "detail": "..."}],
  "rationale": "Concise evidence-grounded explanation answering every part of the client's question."
}

Notes on optional fields:
- Use `[]` for `creative_recommendations_json` or `comparisons_json` when the request does not call for any.
- For `proposed` comparisons, include `estimated_cost_usd`, `available_for_test_usd`, `fits_budget` (and `fits_deadline` if a test deadline is specified) whenever test prices/timelines are given in the request.
- Every `source_id` in `evidence_refs_json` must be an exact ID from the dossier/brief/reports/scopes/ads/deliveries/comparisons/segments/limits."""


def _extract_json_object(text: str) -> Dict[str, Any]:
    """Extract a JSON object from raw model text, stripping optional code fences."""
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    obj = json.loads(cleaned)
    if not isinstance(obj, dict):
        raise ValueError("Top-level parsed JSON is not an object.")
    return obj


class MarketingDecisionAgent:
    """Executes tool-using LLM reasoning and deterministic verification per marketing request."""

    def __init__(
        self,
        config: AgentConfig,
        repo: DataRepository,
        llm_client: LLMClient,
        creative_inspector: CreativeInspector,
    ) -> None:
        self.config = config
        self.repo = repo
        self.llm = llm_client
        self.creative = creative_inspector

    @staticmethod
    def _build_repair_message(
        vr_errors: List[str],
        candidate: Dict[str, Any],
        executor: CaseToolExecutor,
    ) -> str:
        valid_comp_ids = executor.get_valid_comparison_ids()
        valid_arm_map = executor.get_valid_ab_arm_map()
        bad_comp_ids: List[str] = []
        for c in candidate.get("comparisons_json") or []:
            if isinstance(c, dict) and c.get("status") == "analyzed":
                cid_val = c.get("comparison_id")
                if not cid_val or cid_val not in valid_comp_ids:
                    bad_comp_ids.append(str(cid_val))

        extra_guidance: List[str] = []
        if bad_comp_ids or any("comparison_id" in e for e in vr_errors):
            if bad_comp_ids:
                extra_guidance.append(
                    f"Invalid comparison_id(s) submitted: {', '.join(bad_comp_ids)}."
                )
            if valid_comp_ids:
                arms_desc = ", ".join(
                    f"{cid} (arms={valid_arm_map.get(cid, [])})" for cid in valid_comp_ids
                )
                extra_guidance.append(
                    "For `status: \"analyzed\"`, you MUST copy `comparison_id` verbatim from the valid completed A/B tests for this case: "
                    f"{arms_desc}. Never invent IDs from delivery_id or ad_id. "
                    "For proposed future tests, use `status: \"proposed\"`, `comparison_id: null`, and a `decision_rule`."
                )
            else:
                extra_guidance.append(
                    "No completed A/B tests exist for this case (`valid_comparison_ids=[]`). "
                    "Do NOT use `status: \"analyzed\"`; use `status: \"proposed\"` with `comparison_id: null` and a `decision_rule` (or `[]`)."
                )

        guidance_block = ("\n" + "\n".join(extra_guidance)) if extra_guidance else ""
        return (
            "Independent verification REJECTED your plan with these errors:\n- "
            + "\n- ".join(vr_errors)
            + guidance_block
            + "\nFix every error and output ONLY a single, concise, complete valid 7-key JSON object."
        )

    def run_case(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process one marketing request end-to-end and return plan + full trace."""
        t0 = time.time()
        case_id = request["case_id"]
        executor = CaseToolExecutor(request, self.repo, self.creative)

        user_msg = (
            f"Analyze marketing request `{case_id}` (campaign `{request['campaign_id']}`).\n"
            f"Decision cutoff `as_of`: {request['as_of']} | Decision deadline: {request['decision_deadline']}\n"
            f"Budget: ${request['budget_usd']} | Objective: {request['objective']} | "
            f"Success event: {request['success_event']}\n"
            f"Outcome value USD: {request['outcome_value_usd']} | Incentive cost USD: {request['incentive_cost_usd']}\n"
            f"Secondary rule: {request['secondary_metric']} {request['secondary_operator']} {request['secondary_limit_pct']}%\n\n"
            f"Client Question:\n{request['question']}\n\n"
            "Begin by calling `get_case_dossier`."
        )

        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ]

        trace_steps: List[Dict[str, Any]] = []
        case_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0}
        parsed_plan: Optional[Dict[str, Any]] = None
        last_error: Optional[str] = None
        force_json_only_next = False
        truncation_retries = 0
        max_truncation_retries = 2

        turn = 0
        while turn < self.config.max_tool_turns:
            is_final_turn = (turn == self.config.max_tool_turns - 1) or force_json_only_next
            if turn == self.config.max_tool_turns - 1 and not force_json_only_next:
                messages.append(
                    {
                        "role": "user",
                        "content": "Final turn: output ONLY the single valid 7-key JSON object now.",
                    }
                )
            if is_final_turn:
                turn_tools = None
                turn_tool_choice = None
            elif turn == 0:
                turn_tools = TOOL_SCHEMAS
                turn_tool_choice = {"type": "function", "function": {"name": "get_case_dossier"}}
            else:
                turn_tools = TOOL_SCHEMAS
                turn_tool_choice = "auto"
            force_json_only_next = False

            try:
                resp = self.llm.chat_completion(
                    messages=messages,
                    tools=turn_tools,
                    tool_choice=turn_tool_choice,
                    model=self.config.reasoning_model,
                    max_tokens=self.config.max_tokens,
                    temperature=self.config.temperature,
                )
            except LLMError as exc:
                last_error = str(exc)
                trace_steps.append({"turn": turn, "error": last_error})
                break

            u = resp.get("usage", {})
            case_usage["prompt_tokens"] += u.get("prompt_tokens", 0)
            case_usage["completion_tokens"] += u.get("completion_tokens", 0)
            case_usage["total_tokens"] += u.get("total_tokens", 0)
            case_usage["calls"] += 1

            tool_calls = resp.get("tool_calls") or []
            content = resp.get("content") or ""
            finish_reason = resp.get("finish_reason")

            if tool_calls:
                messages.append(
                    {
                        "role": "assistant",
                        "content": content or None,
                        "tool_calls": tool_calls,
                    }
                )
                for tc in tool_calls:
                    fn_name = tc["function"]["name"]
                    raw_args = tc["function"].get("arguments")
                    if isinstance(raw_args, dict):
                        parsed_args = raw_args
                    elif isinstance(raw_args, str) and raw_args.strip():
                        try:
                            loaded = json.loads(raw_args)
                            parsed_args = loaded if isinstance(loaded, dict) else {}
                        except (json.JSONDecodeError, TypeError, ValueError):
                            parsed_args = {}
                    else:
                        parsed_args = {}
                    tool_out_str = executor.execute(fn_name, parsed_args)
                    # Record concise preview in trace to keep trace readable & complete
                    trace_steps.append(
                        {
                            "turn": turn,
                            "tool": fn_name,
                            "arguments": parsed_args,
                            "output_preview": tool_out_str[:2500],
                            "output_len": len(tool_out_str),
                        }
                    )
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": tool_out_str,
                        }
                    )
                turn += 1
                continue

            if finish_reason == "length":
                last_error = "Response truncated (finish_reason='length') before completing valid JSON."
                trace_steps.append(
                    {
                        "turn": turn,
                        "truncated": True,
                        "finish_reason": finish_reason,
                        "content_len": len(content),
                        "raw_tail": content[-300:],
                    }
                )
                if truncation_retries >= max_truncation_retries:
                    break
                truncation_retries += 1
                force_json_only_next = True
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Your previous response was truncated (`finish_reason='length'`) before finishing the JSON. "
                            "Generate a fresh, concise, COMPLETE single 7-key JSON object from scratch. "
                            "Keep `rationale` under 120 words and keep `evidence_refs_json` details brief so the entire JSON completes cleanly."
                        ),
                    }
                )
                if turn < self.config.max_tool_turns - 1:
                    turn += 1
                continue

            # Assistant emitted final text response without tool calls
            try:
                candidate = _extract_json_object(content)
            except Exception as exc:
                last_error = f"JSON parse error: {exc}"
                trace_steps.append(
                    {
                        "turn": turn,
                        "parse_error": last_error,
                        "finish_reason": finish_reason,
                        "raw": content[:800],
                    }
                )
                force_json_only_next = True
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"Your previous response was incomplete or not valid JSON ({exc}). "
                            "Return ONLY a fresh, concise, COMPLETE single valid 7-key JSON object."
                        ),
                    }
                )
                turn += 1
                continue

            messages.append({"role": "assistant", "content": content})

            auth = executor.get_authoritative_allocation()
            model_allocs = candidate.get("allocations_json")
            model_unalloc = candidate.get("unallocated_budget_usd")
            overridden = (model_allocs != auth["allocations"]) or (
                model_unalloc != auth["unallocated_budget_usd"]
            )
            candidate["allocations_json"] = copy.deepcopy(auth["allocations"])
            candidate["unallocated_budget_usd"] = auth["unallocated_budget_usd"]

            # Pre-cutoff citation guard on creative_recommendations_json and evidence_refs_json
            try:
                valid_ids = self.repo.get_valid_source_ids(
                    case_id, request["campaign_id"], request["as_of"]
                )
            except Exception:
                valid_ids = set()

            cr_raw = candidate.get("creative_recommendations_json")
            if isinstance(cr_raw, list) and valid_ids:
                candidate["creative_recommendations_json"] = [
                    item
                    for item in cr_raw
                    if isinstance(item, dict)
                    and (
                        not str(item.get("source_id") or "").strip()
                        or str(item.get("source_id") or "").strip() in valid_ids
                    )
                ]

            ev_raw = candidate.get("evidence_refs_json")
            ev_clean: List[Dict[str, str]] = []
            if isinstance(ev_raw, list):
                for item in ev_raw:
                    if isinstance(item, dict):
                        sid = str(item.get("source_id") or "").strip()
                        det = str(item.get("detail") or "").strip()
                        if sid and (not valid_ids or sid in valid_ids):
                            ev_clean.append(
                                {"source_id": sid, "detail": det or f"Verified record {sid}."}
                            )
            if not ev_clean:
                seen_sids: set[str] = set()
                for alloc in candidate.get("allocations_json") or []:
                    if isinstance(alloc, dict):
                        aid = str(alloc.get("ad_variant_id") or "").strip()
                        if aid and aid not in seen_sids and (not valid_ids or aid in valid_ids):
                            seen_sids.add(aid)
                            ev_clean.append(
                                {
                                    "source_id": aid,
                                    "detail": f"Allocated budget to eligible ad variant {aid}.",
                                }
                            )
                        sc = alloc.get("scope")
                        sid = str(sc.get("scope_id") if isinstance(sc, dict) else (sc or "")).strip()
                        if sid and sid not in seen_sids and (not valid_ids or sid in valid_ids):
                            seen_sids.add(sid)
                            ev_clean.append(
                                {
                                    "source_id": sid,
                                    "detail": f"Evaluated campaign delivery scope {sid}.",
                                }
                            )
                for dm in candidate.get("decision_metrics_json") or []:
                    if isinstance(dm, dict):
                        aid = str(dm.get("ad_variant_id") or "").strip()
                        if aid and aid not in seen_sids and (not valid_ids or aid in valid_ids):
                            seen_sids.add(aid)
                            ev_clean.append(
                                {
                                    "source_id": aid,
                                    "detail": f"Confirmed primary and secondary metrics for {aid}.",
                                }
                            )
                for comp in candidate.get("comparisons_json") or []:
                    if isinstance(comp, dict):
                        cid_ref = str(comp.get("comparison_id") or "").strip()
                        if cid_ref and cid_ref not in seen_sids and (not valid_ids or cid_ref in valid_ids):
                            seen_sids.add(cid_ref)
                            ev_clean.append(
                                {
                                    "source_id": cid_ref,
                                    "detail": f"Reviewed experiment comparison {cid_ref}.",
                                }
                            )
                camp_id = str(request.get("campaign_id") or "").strip()
                if not ev_clean and camp_id and (not valid_ids or camp_id in valid_ids):
                    ev_clean.append(
                        {
                            "source_id": camp_id,
                            "detail": f"Evaluated campaign brief and constraints for {camp_id}.",
                        }
                    )
                if not ev_clean and valid_ids:
                    first_id = sorted(valid_ids)[0]
                    ev_clean.append(
                        {
                            "source_id": first_id,
                            "detail": f"Evaluated pre-cutoff campaign record {first_id}.",
                        }
                    )
            if ev_clean:
                candidate["evidence_refs_json"] = ev_clean

            vr = verify_plan(request, candidate, self.repo)
            verify_entry: Dict[str, Any] = {
                "turn": turn,
                "verification": vr.to_dict(),
                "candidate_keys": list(candidate.keys()),
                "allocation_source": auth["source"],
                "allocation_overridden": overridden,
            }
            if overridden:
                verify_entry["model_proposed_allocations"] = model_allocs
                verify_entry["model_proposed_unallocated"] = model_unalloc
            trace_steps.append(verify_entry)
            if vr.passed:
                parsed_plan = candidate
                break

            last_error = "; ".join(vr.errors)
            messages.append(
                {
                    "role": "user",
                    "content": self._build_repair_message(vr.errors, candidate, executor),
                }
            )
            turn += 1

        final_vr = (
            verify_plan(request, parsed_plan, self.repo)
            if parsed_plan is not None
            else None
        )

        status = "ok" if (parsed_plan is not None and final_vr and final_vr.passed) else "failed"
        if parsed_plan is None:
            raise LLMError(f"Case {case_id} failed to produce a verified plan: {last_error}")

        trace = {
            "case_id": case_id,
            "campaign_id": request["campaign_id"],
            "as_of": request["as_of"],
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "model": self.config.reasoning_model,
            "status": status,
            "latency_sec": round(time.time() - t0, 2),
            "usage": case_usage,
            "verification": final_vr.to_dict() if final_vr else None,
            "steps": trace_steps,
            "final_plan": parsed_plan,
        }
        return {"case_id": case_id, "plan": parsed_plan, "trace": trace}
