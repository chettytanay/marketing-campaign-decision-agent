# Independent Evaluation Report (SCORED Run)

## Aggregate Scorecard

- **Cases Evaluated:** 500
- **PASS:** 434 (86.8%)
- **PASS_WITH_WARNINGS:** 66 (13.2%)
- **FAIL:** 0 (0.0%)
- **Evidence Retrieval & Cutoff Pass:** 500/500
- **Reasoning & Metric Consistency Pass:** 500/500
- **Decision & Constraint Compliance Pass:** 500/500

## Baseline & Historical Cutoff Comparison

| Strategy | Total Allocated (USD) | Compliant Spend % | Constraint-Safe Cases % | Projected Outcomes / $100 |
| --- | ---: | ---: | ---: | ---: |
| AI Agent (Ours) | 62939.0 | 97.51% | 97.8% | 19.36 |
| Baseline: Equal Eligible | 66933.72 | 85.62% | 73.0% | 17.04 |
| Baseline: Naive CTR | 67378.0 | 79.18% | 76.2% | 17.63 |
| Baseline: Conservative Greedy | 61595.0 | 100.0% | 100.0% | 19.48 |

## Per-Case Evaluation Verdicts

| case_id | campaign_id | objective | verdict | evidence | reasoning | decision | tools_used | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| case_36 | campaign_02 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_37 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_38 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_41 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_43 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_44 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_46 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_47 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_48 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_49 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_50 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_52 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_54 | campaign_09 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_55 | campaign_10 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | Rationale uses strong causal phrasing without an analyzed A/B comparison. |
| case_57 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_58 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_59 | campaign_22 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_60 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_61 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_62 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_63 | campaign_06 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_64 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_65 | campaign_13 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | Rationale uses strong causal phrasing without an analyzed A/B comparison. |
| case_67 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_68 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_70 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_71 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_video_segments, inspect_creative_asset, get_peer_benchmarks, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_72 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_73 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_74 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_75 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_76 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_77 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_78 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, get_peer_benchmarks, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_80 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_peer_benchmarks, calculate_budget_and_scenarios, inspect_creative_asset, validate_plan | All checks passed. |
| case_81 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_82 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_83 | campaign_17 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | Rationale uses strong causal phrasing without an analyzed A/B comparison. |
| case_85 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_86 | campaign_27 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_87 | campaign_03 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_88 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_89 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_90 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_91 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_93 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_94 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_99 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_100 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_101 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, get_peer_benchmarks, validate_plan | All checks passed. |
| case_102 | campaign_03 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_103 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_106 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_107 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_109 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_111 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_112 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_113 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_114 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_115 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_116 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_117 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_118 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_119 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_121 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, inspect_creative_asset, validate_plan | All checks passed. |
| case_122 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_123 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, get_peer_benchmarks, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_124 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, inspect_creative_asset, validate_plan | All checks passed. |
| case_126 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_video_segments, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_127 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_video_segments, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_128 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_129 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_131 | campaign_02 | max_confirmed_outcomes | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | Rationale uses strong causal phrasing without an analyzed A/B comparison. |
| case_132 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, get_peer_benchmarks, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_133 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_134 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_135 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_138 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_video_segments, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_139 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_140 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_141 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_142 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_143 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_145 | campaign_20 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_147 | campaign_12 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | Rationale uses strong causal phrasing without an analyzed A/B comparison. |
| case_148 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_149 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_150 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_151 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_152 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_153 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_155 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_156 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_157 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_158 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_160 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_161 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, get_peer_benchmarks, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_162 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_164 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_165 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_166 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_168 | campaign_06 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | Rationale uses strong causal phrasing without an analyzed A/B comparison. |
| case_169 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_170 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_171 | campaign_15 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | Rationale uses strong causal phrasing without an analyzed A/B comparison. |
| case_172 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, get_peer_benchmarks, inspect_creative_asset, validate_plan | All checks passed. |
| case_173 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_175 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_176 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_177 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_178 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_179 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_180 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_182 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_183 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_184 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, get_peer_benchmarks, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_188 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_189 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_190 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, calculate_budget_and_scenarios, inspect_creative_asset, validate_plan | All checks passed. |
| case_191 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_192 | campaign_25 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_193 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_195 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_196 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_197 | campaign_17 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_198 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_199 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_200 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_201 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_202 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_205 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, inspect_creative_asset, validate_plan | All checks passed. |
| case_207 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_208 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_209 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_210 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, inspect_creative_asset, validate_plan | All checks passed. |
| case_211 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_212 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_213 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_214 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_215 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_216 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_video_segments, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_217 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_218 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_219 | campaign_03 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_221 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, inspect_creative_asset, validate_plan | All checks passed. |
| case_222 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_224 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_225 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_226 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_227 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_228 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_video_segments, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_229 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_231 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_232 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, get_peer_benchmarks, validate_plan | All checks passed. |
| case_233 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_234 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_235 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_236 | campaign_03 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_video_segments, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_237 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_video_segments, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_238 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_240 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_241 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_242 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_243 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_244 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_245 | campaign_07 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_246 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_video_segments, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_247 | campaign_28 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_249 | campaign_03 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_250 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_251 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_253 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_254 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_255 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_256 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_257 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_258 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_260 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_261 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_263 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_264 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_265 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_266 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_267 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_268 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, get_video_segments, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_270 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_272 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_273 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_274 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_275 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_276 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_277 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_281 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_282 | campaign_07 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_283 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_285 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_287 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_288 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_289 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_290 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_291 | campaign_27 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_293 | campaign_03 | max_confirmed_outcomes | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | Video segments existed for video question but get_video_segments was not called. |
| case_294 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_295 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_296 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_297 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_298 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_299 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_300 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_peer_benchmarks, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_302 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_303 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_304 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_305 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_306 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_307 | campaign_09 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_308 | campaign_28 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_309 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_311 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_312 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_313 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_314 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_315 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_316 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_317 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_318 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_319 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, get_completed_ab_tests, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_320 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_322 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_323 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_325 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_326 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_327 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_328 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, get_peer_benchmarks, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_329 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_330 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_331 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_332 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, inspect_creative_asset, validate_plan | All checks passed. |
| case_333 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, inspect_creative_asset, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_334 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_335 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_336 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_337 | campaign_05 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_339 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_340 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_342 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_343 | campaign_18 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_346 | campaign_20 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_347 | campaign_08 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_348 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_349 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_350 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier, calculate_budget_and_scenarios, validate_plan | All checks passed. |
| case_351 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_352 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_353 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_354 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_355 | campaign_30 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_358 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_359 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_360 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_361 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_362 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_364 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_365 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_366 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_367 | campaign_03 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_370 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_371 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_372 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_374 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_375 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_376 | campaign_23 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called.; Video segments existed for video question but get_video_segments was not called. |
| case_377 | campaign_03 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_378 | campaign_22 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_379 | campaign_29 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_380 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_382 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_383 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_384 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_385 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_386 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_387 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_388 | campaign_19 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_389 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_390 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_391 | campaign_18 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_392 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_393 | campaign_01 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_394 | campaign_03 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_395 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_396 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_397 | campaign_27 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_398 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_399 | campaign_26 | net_value | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_400 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_401 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_402 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_404 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_406 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_407 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_408 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_409 | campaign_01 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_411 | campaign_19 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_412 | campaign_03 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_413 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_414 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_415 | campaign_15 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_416 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_417 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_418 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_419 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_421 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_422 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_423 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_424 | campaign_10 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_425 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_426 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_427 | campaign_29 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_429 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_430 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_431 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_432 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_433 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_434 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_435 | campaign_18 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_436 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_437 | campaign_27 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_438 | campaign_13 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_440 | campaign_06 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_441 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_442 | campaign_03 | max_confirmed_outcomes | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Video segments existed for video question but get_video_segments was not called. |
| case_443 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_444 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_446 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_447 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_448 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_449 | campaign_20 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_450 | campaign_27 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_451 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_452 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_453 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_454 | campaign_08 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_455 | campaign_19 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_456 | campaign_09 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called.; Video segments existed for video question but get_video_segments was not called. |
| case_457 | campaign_16 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_458 | campaign_11 | net_value | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_459 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_460 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_461 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_462 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_463 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_464 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_465 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_466 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_467 | campaign_03 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_468 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_469 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_470 | campaign_22 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_471 | campaign_07 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_472 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_473 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_474 | campaign_26 | net_value | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_477 | campaign_03 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_479 | campaign_25 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_480 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_481 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_482 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_483 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_484 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_485 | campaign_10 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_486 | campaign_14 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_487 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_488 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_490 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_491 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_492 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_494 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_495 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_497 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_498 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_499 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_500 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_501 | campaign_14 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_502 | campaign_01 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_503 | campaign_29 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_505 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_507 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_510 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_512 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_513 | campaign_22 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_514 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_515 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_516 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_517 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_518 | campaign_27 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_519 | campaign_05 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_520 | campaign_03 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_521 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_522 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_523 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_525 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_526 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_528 | campaign_21 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_529 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_531 | campaign_23 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_532 | campaign_02 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_533 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_534 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_535 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_536 | campaign_23 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called.; Video segments existed for video question but get_video_segments was not called. |
| case_537 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_538 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_539 | campaign_01 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_541 | campaign_30 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_542 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_543 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_544 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_545 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_546 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_547 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_548 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_550 | campaign_02 | max_confirmed_outcomes | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_551 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_552 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_553 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_554 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_555 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_556 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_557 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_559 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_561 | campaign_15 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_562 | campaign_12 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_565 | campaign_28 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_567 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_568 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_569 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_570 | campaign_03 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_571 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_572 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_573 | campaign_24 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_574 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_575 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_576 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_577 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_578 | campaign_23 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_579 | campaign_05 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_580 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_581 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_582 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_584 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_585 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_586 | campaign_17 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_587 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_588 | campaign_20 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_589 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_590 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_591 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_592 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_593 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_595 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_596 | campaign_09 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_597 | campaign_02 | max_confirmed_outcomes | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_598 | campaign_07 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_599 | campaign_13 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_600 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_601 | campaign_03 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_602 | campaign_28 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_603 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_604 | campaign_16 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_605 | campaign_15 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_606 | campaign_11 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_607 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_608 | campaign_06 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_609 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_610 | campaign_26 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_611 | campaign_29 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_612 | campaign_06 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_613 | campaign_24 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_614 | campaign_04 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_617 | campaign_20 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_618 | campaign_09 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_619 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_620 | campaign_14 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_621 | campaign_19 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_622 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_624 | campaign_25 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_625 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_626 | campaign_18 | net_value | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_627 | campaign_30 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_628 | campaign_18 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_629 | campaign_17 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_631 | campaign_21 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_632 | campaign_17 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_634 | campaign_08 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_635 | campaign_30 | cost_per_outcome | **PASS** | PASS | PASS | PASS | get_case_dossier | All checks passed. |
| case_638 | campaign_16 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_639 | campaign_16 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_640 | campaign_19 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_641 | campaign_19 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_642 | campaign_23 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
| case_643 | campaign_23 | cost_per_outcome | **PASS_WITH_WARNINGS** | PASS | PASS | PASS | get_case_dossier | Completed A/B tests existed at cutoff but get_completed_ab_tests was not called. |
