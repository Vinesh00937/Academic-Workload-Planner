# Test execution results

Executed: 2026-12-20 06:34 &nbsp; Command: `pytest --cov=app`

**Total:** 118 &nbsp; **Passed:** 118 &nbsp; **Failed:** 0 &nbsp; **Skipped:** 0 &nbsp; **Line coverage (app/):** 96%

| Test ID | Module | Test function (parametrised cases are listed individually) | Result |
|---|---|---|---|
| UT-AUT-01 | `test_auth_security` | `test_ut_aut_01_password_is_hashed_and_verified` | PASS |
| UT-AUT-02 | `test_auth_security` | `test_ut_aut_02_verify_handles_garbage_hash` | PASS |
| UT-AUT-03 | `test_auth_security` | `test_ut_aut_03_register_then_login_succeeds` | PASS |
| UT-AUT-04 | `test_auth_security` | `test_ut_aut_04_wrong_password_and_unknown_user_fail_with_same_message` | PASS |
| UT-AUT-05 | `test_auth_security` | `test_ut_aut_05_registration_validation[ab-a@b.co-Passw0rd1]` | PASS |
| UT-AUT-05 | `test_auth_security` | `test_ut_aut_05_registration_validation[bad name-a@b.co-Passw0rd1]` | PASS |
| UT-AUT-05 | `test_auth_security` | `test_ut_aut_05_registration_validation[okname-not-an-email-Passw0rd1]` | PASS |
| UT-AUT-05 | `test_auth_security` | `test_ut_aut_05_registration_validation[okname-a@b.co-short1]` | PASS |
| UT-AUT-05 | `test_auth_security` | `test_ut_aut_05_registration_validation[okname-a@b.co-onlyletters]` | PASS |
| UT-AUT-05 | `test_auth_security` | `test_ut_aut_05_registration_validation[okname-a@b.co-12345678]` | PASS |
| UT-AUT-05 | `test_auth_security` | `test_ut_aut_05_registration_validation[okname-a@b.co-A1xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx]` | PASS |
| UT-AUT-06 | `test_auth_security` | `test_ut_aut_06_duplicate_username_or_email_rejected` | PASS |
| UT-AUT-07 | `test_auth_security` | `test_ut_aut_07_deactivated_user_cannot_login` | PASS |
| UT-JWT-01 | `test_auth_security` | `test_ut_jwt_01_claims_and_expiry_are_correct` | PASS |
| UT-TOK-01 | `test_auth_security` | `test_ut_tok_01_missing_token_rejected` | PASS |
| UT-TOK-02 | `test_auth_security` | `test_ut_tok_02_malformed_token_rejected[abc]` | PASS |
| UT-TOK-02 | `test_auth_security` | `test_ut_tok_02_malformed_token_rejected[a.b.c]` | PASS |
| UT-TOK-02 | `test_auth_security` | `test_ut_tok_02_malformed_token_rejected[Bearer xyz]` | PASS |
| UT-TOK-02 | `test_auth_security` | `test_ut_tok_02_malformed_token_rejected[....]` | PASS |
| UT-TOK-02 | `test_auth_security` | `test_ut_tok_02_malformed_token_rejected[eyJhbGciOiJIUzI1NiJ9.e30.x]` | PASS |
| UT-TOK-03 | `test_auth_security` | `test_ut_tok_03_expired_token_rejected` | PASS |
| UT-TOK-04 | `test_auth_security` | `test_ut_tok_04_invalid_signature_rejected` | PASS |
| UT-TOK-05 | `test_auth_security` | `test_ut_tok_05_alg_none_and_missing_claims_rejected` | PASS |
| UT-TOK-06 | `test_auth_security` | `test_ut_tok_06_tampered_payload_rejected` | PASS |
| UT-AZN-01 | `test_auth_security` | `test_ut_azn_01_role_restriction_enforced` | PASS |
| UT-AZN-02 | `test_auth_security` | `test_ut_azn_02_token_for_deleted_or_deactivated_user_rejected` | PASS |
| UT-CFL-01 | `test_conflicts_analytics` | `test_ut_cfl_01_no_conflicts_for_light_load` | PASS |
| UT-CFL-02 | `test_conflicts_analytics` | `test_ut_cfl_02_overloaded_day_and_insufficient_time` | PASS |
| UT-CFL-03 | `test_conflicts_analytics` | `test_ut_cfl_03_clustered_deadlines` | PASS |
| UT-CFL-04 | `test_conflicts_analytics` | `test_ut_cfl_04_dependency_finishes_after_dependent_deadline` | PASS |
| UT-CFL-05 | `test_conflicts_analytics` | `test_ut_cfl_05_dependency_without_enough_combined_time` | PASS |
| UT-CFL-06 | `test_conflicts_analytics` | `test_ut_cfl_06_overdue_detected_and_done_ignored` | PASS |
| UT-ANA-01 | `test_conflicts_analytics` | `test_ut_ana_01_progress_values_are_derived_from_data` | PASS |
| UT-ANA-02 | `test_conflicts_analytics` | `test_ut_ana_02_empty_task_list` | PASS |
| UT-ANA-03 | `test_conflicts_analytics` | `test_ut_ana_03_values_change_when_data_changes` | PASS |
| UT-DEP-01 | `test_dependency` | `test_ut_dep_01_incomplete_prerequisite_blocks_completion` | PASS |
| UT-DEP-02 | `test_dependency` | `test_ut_dep_02_completed_prerequisites_permit_completion` | PASS |
| UT-DEP-03 | `test_dependency` | `test_ut_dep_03_self_dependency_rejected` | PASS |
| UT-DEP-04 | `test_dependency` | `test_ut_dep_04_direct_cycle_rejected` | PASS |
| UT-DEP-05 | `test_dependency` | `test_ut_dep_05_transitive_cycle_rejected` | PASS |
| UT-DEP-06 | `test_dependency` | `test_ut_dep_06_duplicate_rejected_and_diamond_allowed` | PASS |
| UT-DEP-07 | `test_dependency` | `test_ut_dep_07_reopen_blocked_when_dependent_done` | PASS |
| UT-PRI-01 | `test_priority` | `test_ut_pri_01_normal_values_match_hand_calculation` | PASS |
| UT-PRI-02 | `test_priority` | `test_ut_pri_02_minimum_values` | PASS |
| UT-PRI-03 | `test_priority` | `test_ut_pri_03_maximum_values_are_clamped_to_100` | PASS |
| UT-PRI-04 | `test_priority` | `test_ut_pri_04_invalid_importance_rejected[0]` | PASS |
| UT-PRI-04 | `test_priority` | `test_ut_pri_04_invalid_importance_rejected[6]` | PASS |
| UT-PRI-04 | `test_priority` | `test_ut_pri_04_invalid_importance_rejected[-1]` | PASS |
| UT-PRI-04 | `test_priority` | `test_ut_pri_04_invalid_importance_rejected[3.5]` | PASS |
| UT-PRI-04 | `test_priority` | `test_ut_pri_04_invalid_importance_rejected[3]` | PASS |
| UT-PRI-04 | `test_priority` | `test_ut_pri_04_invalid_importance_rejected[None]` | PASS |
| UT-PRI-04 | `test_priority` | `test_ut_pri_04_invalid_importance_rejected[True]` | PASS |
| UT-PRI-05 | `test_priority` | `test_ut_pri_05_negative_effort_rejected` | PASS |
| UT-PRI-06 | `test_priority` | `test_ut_pri_06_zero_or_invalid_capacity_rejected[0]` | PASS |
| UT-PRI-06 | `test_priority` | `test_ut_pri_06_zero_or_invalid_capacity_rejected[-2.0]` | PASS |
| UT-PRI-06 | `test_priority` | `test_ut_pri_06_zero_or_invalid_capacity_rejected[nan]` | PASS |
| UT-PRI-06 | `test_priority` | `test_ut_pri_06_zero_or_invalid_capacity_rejected[None]` | PASS |
| UT-PRI-07 | `test_priority` | `test_ut_pri_07_overdue_forces_maximum_urgency` | PASS |
| UT-PRI-08 | `test_priority` | `test_ut_pri_08_done_tasks_score_zero` | PASS |
| UT-PRI-09 | `test_priority` | `test_ut_pri_09_monotonic_in_importance_deadline_and_dependents` | PASS |
| UT-PRI-10 | `test_priority` | `test_ut_pri_10_label_thresholds[75-Critical]` | PASS |
| UT-PRI-10 | `test_priority` | `test_ut_pri_10_label_thresholds[74.9-High]` | PASS |
| UT-PRI-10 | `test_priority` | `test_ut_pri_10_label_thresholds[50-High]` | PASS |
| UT-PRI-10 | `test_priority` | `test_ut_pri_10_label_thresholds[49.9-Medium]` | PASS |
| UT-PRI-10 | `test_priority` | `test_ut_pri_10_label_thresholds[25-Medium]` | PASS |
| UT-PRI-10 | `test_priority` | `test_ut_pri_10_label_thresholds[24.9-Low]` | PASS |
| UT-PRI-10 | `test_priority` | `test_ut_pri_10_label_thresholds[0-Low]` | PASS |
| UT-PRI-11 | `test_priority` | `test_ut_pri_11_rank_orders_by_score_and_puts_done_last` | PASS |
| UT-PRI-12 | `test_priority` | `test_ut_pri_12_dependency_boost_applied_in_ranking` | PASS |
| UT-SCH-01 | `test_scheduler` | `test_ut_sch_01_capacity_never_exceeded` | PASS |
| UT-SCH-02 | `test_scheduler` | `test_ut_sch_02_allocation_never_exceeds_remaining_effort` | PASS |
| UT-SCH-03 | `test_scheduler` | `test_ut_sch_03_deadlines_respected` | PASS |
| UT-SCH-04 | `test_scheduler` | `test_ut_sch_04_prerequisite_finished_before_dependent_starts` | PASS |
| UT-SCH-05 | `test_scheduler` | `test_ut_sch_05_unschedulable_task_is_reported_not_dropped` | PASS |
| UT-SCH-06 | `test_scheduler` | `test_ut_sch_06_overdue_task_reported` | PASS |
| UT-SCH-07 | `test_scheduler` | `test_ut_sch_07_dependent_of_unschedulable_prerequisite_is_reported` | PASS |
| UT-SCH-08 | `test_scheduler` | `test_ut_sch_08_zero_capacity_everything_unschedulable` | PASS |
| UT-SCH-09 | `test_scheduler` | `test_ut_sch_09_session_length_respected` | PASS |
| UT-SCH-10 | `test_scheduler` | `test_ut_sch_10_max_course_hours_per_day_respected` | PASS |
| UT-SCH-11 | `test_scheduler` | `test_ut_sch_11_done_tasks_are_ignored_and_empty_input_is_safe` | PASS |
| UT-SCH-12 | `test_scheduler` | `test_ut_sch_12_higher_priority_task_is_scheduled_first` | PASS |
| UT-SCH-13 | `test_scheduler` | `test_ut_sch_13_invalid_parameters_rejected` | PASS |
| UT-SCH-14 | `test_scheduler` | `test_ut_sch_14_deterministic` | PASS |
| UT-WRK-01 | `test_workload` | `test_ut_wrk_01_total_is_correct_for_a_week` | PASS |
| UT-WRK-02 | `test_workload` | `test_ut_wrk_02_capacity_not_exceeded` | PASS |
| UT-WRK-03 | `test_workload` | `test_ut_wrk_03_capacity_exceeded_flags_days` | PASS |
| UT-WRK-04 | `test_workload` | `test_ut_wrk_04_empty_task_list` | PASS |
| UT-WRK-05 | `test_workload` | `test_ut_wrk_05_zero_available_hours` | PASS |
| UT-WRK-06 | `test_workload` | `test_ut_wrk_06_done_tasks_and_partial_progress` | PASS |
| UT-WRK-07 | `test_workload` | `test_ut_wrk_07_date_override_changes_capacity` | PASS |
| UT-WRK-08 | `test_workload` | `test_ut_wrk_08_end_before_start_rejected` | PASS |
| UT-WRK-09 | `test_workload` | `test_ut_wrk_09_overdue_task_loads_today` | PASS |
| IT-AUT-01 | `test_auth_flow` | `test_it_aut_01_register_login_jwt_and_protected_access` | PASS |
| IT-AUT-02 | `test_auth_flow` | `test_it_aut_02_duplicate_registration_and_bad_login` | PASS |
| IT-AUT-03 | `test_auth_flow` | `test_it_aut_03_no_token_is_denied_on_every_protected_route` | PASS |
| IT-AUT-04 | `test_auth_flow` | `test_it_aut_04_expired_token_denied` | PASS |
| IT-AUT-05 | `test_auth_flow` | `test_it_aut_05_tampered_and_forged_tokens_denied` | PASS |
| IT-AUT-06 | `test_auth_flow` | `test_it_aut_06_malformed_authorization_header_denied` | PASS |
| IT-AZN-01 | `test_auth_flow` | `test_it_azn_01_student_cannot_use_admin_endpoints` | PASS |
| IT-AZN-02 | `test_auth_flow` | `test_it_azn_02_admin_sees_aggregates_only_and_cannot_read_student_data` | PASS |
| IT-AZN-03 | `test_auth_flow` | `test_it_azn_03_admin_can_deactivate_user_and_token_stops_working` | PASS |
| IT-ISO-01 | `test_isolation` | `test_it_iso_01_user_b_cannot_read_update_or_delete_user_a_task` | PASS |
| IT-ISO-02 | `test_isolation` | `test_it_iso_02_user_b_cannot_touch_user_a_course` | PASS |
| IT-ISO-03 | `test_isolation` | `test_it_iso_03_dependencies_cannot_cross_users` | PASS |
| IT-ISO-04 | `test_isolation` | `test_it_iso_04_analytics_conflicts_schedule_and_workload_are_per_user` | PASS |
| IT-ISO-05 | `test_isolation` | `test_it_iso_05_availability_is_per_user_and_errors_do_not_leak` | PASS |
| IT-SEED-01 | `test_seed` | `test_it_seed_01_demo_dataset_matches_brief` | PASS |
| IT-SEED-02 | `test_seed` | `test_it_seed_02_seeded_user_can_log_in_and_schedule` | PASS |
| IT-TSK-01 | `test_workflows` | `test_it_tsk_01_create_task_priority_persist_and_retrieve` | PASS |
| IT-TSK-02 | `test_workflows` | `test_it_tsk_02_crud_and_validation` | PASS |
| IT-TSK-03 | `test_workflows` | `test_it_tsk_03_course_crud_and_duplicate_code` | PASS |
| IT-DEP-01 | `test_workflows` | `test_it_dep_01_completion_rules_through_the_api` | PASS |
| IT-DEP-02 | `test_workflows` | `test_it_dep_02_self_and_circular_dependencies_rejected` | PASS |
| IT-SCH-01 | `test_workflows` | `test_it_sch_01_schedule_respects_capacity_and_constraints` | PASS |
| IT-SCH-02 | `test_workflows` | `test_it_sch_02_unschedulable_work_is_reported` | PASS |
| IT-SCH-03 | `test_workflows` | `test_it_sch_03_preferences_and_date_override_affect_schedule` | PASS |
| IT-ANA-01 | `test_workflows` | `test_it_ana_01_workload_conflicts_and_analytics_reflect_data` | PASS |
| IT-SEC-01 | `test_workflows` | `test_it_sec_01_test_database_is_isolated_from_demo_database` | PASS |

Verified by Susheel Kumar (2412189) on 21 December 2026: 118 tests passed.
