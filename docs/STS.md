---
title: "Software Test Specification (STS)"
subtitle: "Academic Workload Planner - CSC3109 Introduction to Software Engineering"
---

**Institution:** SZABIST University Larkana, Department of Computer Science  
**Instructor:** Abdul Muqtadar  
**Team members:** Vinesh Kumar (2412194), Shaheer Ahmed (2412187), Susheel Kumar (2412189)  
**Version:** 1.0 &nbsp; **Date:** 20 December 2026

# 1. Test strategy

| Level | Scope | Tooling | Isolation |
|---|---|---|---|
| Unit | Pure business modules (priority, workload, dependency, scheduler, conflicts, analytics) and security helpers (bcrypt, JWT, token classes, role checks) | pytest | No database, no network |
| Integration | Full request path: FastAPI + services + repositories + SQLite; registration, login, JWT, ownership, workflows, schedule, seed data | pytest + FastAPI `TestClient` | A new temporary SQLite file per test (`tmp_path`); `planner.db` is never opened |
| Security / access control | Token attacks, role restrictions, cross-user access, admin restrictions, deactivated accounts | included in the two levels above (IDs `UT-TOK`, `UT-AZN`, `IT-AUT`, `IT-AZN`, `IT-ISO`) | as above |
| CI | Every push and pull request | GitHub Actions (`.github/workflows/ci.yml`) | test-only `JWT_SECRET` and temp DB path from workflow configuration |
| Manual UI walkthrough | Usability and dashboard behaviour (section 8) | browser | demo database |

**Entry criteria:** code compiles, dependencies installed. **Exit criteria:** all automated tests pass; coverage of `app/` >= 85 %; CI is green.  
**Approach:** boundary-value analysis (importance 0/1/5/6, effort 0/negative, capacity 0), equivalence classes (valid/invalid tokens), negative testing for every security rule, and invariants for the scheduler (capacity, remaining effort, deadlines, prerequisite order).

# 2. Test environment and data

* Python 3.12, pytest 9, SQLite 3, test-only secret `JWT_SECRET=ci-test-secret-not-real-...` (never a production secret).
* **Unit test data:** fixed date `2026-03-02` (a Monday) so results are deterministic; 24 h-style capacity profiles such as 0, 2 and 3 h/day.
* **Integration test data:** users `alice` and `bob` (password `Passw0rdTest`), small courses/tasks created through the API with dates relative to today.
* **Seed test data:** `app.db.seed.seed_demo` creates two students (7 courses/71 tasks and 6 courses/56 tasks) and one administrator in a temporary database.

# 3. Unit test cases

All "Actual result" entries are **Pass**; the run log is in section 7 and `docs/test_results.md`.

## 3.1 Priority calculation (FR-02)
| ID | Description and input | Expected result |
|---|---|---|
| UT-PRI-01 | Due in 4 days, I=4, E=6 h, C=3 | Score 17.5, label Low (hand calculation, SDS 7.1) |
| UT-PRI-02 | Minimum values: I=1, E=0, due in 100 days | Score between 0 and 1 |
| UT-PRI-03 | Maximum values: overdue, I=5, E=500, C=0.5, 9 dependents | Score clamped to 100 |
| UT-PRI-04 | Importance 0, 6, -1, 3.5, "3", None, True | `ValueError` |
| UT-PRI-05 | Negative effort | `ValueError` |
| UT-PRI-06 | Capacity 0, -2, NaN, None | `ValueError` |
| UT-PRI-07 | Overdue vs due today | Overdue scores higher; urgency = 1.0 |
| UT-PRI-08 | Status Done | Score 0 |
| UT-PRI-09 | More importance / closer deadline / more dependents; boost cap | Score increases; boost capped at 5 dependents |
| UT-PRI-10 | Boundary scores 75, 74.9, 50, 49.9, 25, 24.9, 0 | Critical, High, High, Medium, Medium, Low, Low |
| UT-PRI-11 | Rank three tasks incl. Done | Descending score, Done last with score 0 |
| UT-PRI-12 | Two tasks depend on task 1 | Task 1 ranked first |

## 3.2 Workload calculation (FR-03)
| ID | Description and input | Expected result |
|---|---|---|
| UT-WRK-01 | One 6 h task due in 2 days, 2 h/day, week period | Total 6 h, capacity 14 h, due-in-period 6 h |
| UT-WRK-02 | 4 h task due in 3 days, 2 h/day | Not overloaded |
| UT-WRK-03 | 8 h task due in 1 day, 2 h/day | Overloaded; both days flagged |
| UT-WRK-04 | Empty task list | Total 0, not overloaded |
| UT-WRK-05 | Zero available hours (with work / without work) | Overloaded with undefined utilisation / not overloaded |
| UT-WRK-06 | Done task and partially completed task | Only remaining hours counted (1 h) |
| UT-WRK-07 | Date override of 0.5 h | Override replaces weekday capacity |
| UT-WRK-08 | End date before start date | `ValueError` |
| UT-WRK-09 | Overdue 3 h task | Loads today and is overloaded |

## 3.3 Dependency validation (FR-06)
| ID | Description | Expected result |
|---|---|---|
| UT-DEP-01 | Prerequisite In Progress | Completion blocked |
| UT-DEP-02 | All prerequisites Done / none | Completion permitted |
| UT-DEP-03 | Task depends on itself | Rejected |
| UT-DEP-04 | Direct cycle (A->B then B->A) | Rejected |
| UT-DEP-05 | Transitive cycle over 4 tasks; edge in chain direction | Cycle rejected; same-direction edge accepted |
| UT-DEP-06 | Duplicate edge; diamond graph | Duplicate rejected; diamond accepted |
| UT-DEP-07 | Reopen prerequisite whose dependent is Done / not Done | Rejected / accepted |

## 3.4 Schedule generation (FR-05)
| ID | Description | Expected result |
|---|---|---|
| UT-SCH-01 | Four 7 h tasks, 3 h/day | No day above 3 h |
| UT-SCH-02 | Tasks with partial progress | Allocated hours equal remaining effort exactly |
| UT-SCH-03 | Due in 2 and 10 days | No allocation after a due date |
| UT-SCH-04 | Important dependent with unimportant prerequisite | Prerequisite fully allocated before the first dependent allocation |
| UT-SCH-05 | 20 h task, only 6 h available | Reported unschedulable (14 h short); 6 h partial plan |
| UT-SCH-06 | Overdue task | Reported as overdue, nothing allocated |
| UT-SCH-07 | Prerequisite unschedulable | Dependent also reported, reason mentions prerequisite |
| UT-SCH-08 | Zero capacity | No allocations; task reported |
| UT-SCH-09 | Session length 1.5 h, 5 h task | Sessions <= 1.5 h, total 5 h |
| UT-SCH-10 | Max 2 h per course per day | Never exceeded |
| UT-SCH-11 | Done task; empty input | Nothing scheduled, no error |
| UT-SCH-12 | High-priority vs low-priority task | High priority first |
| UT-SCH-13 | Session length 0; negative course limit | `ValueError` |
| UT-SCH-14 | Same input twice | Identical output |

## 3.5 Conflicts and analytics (FR-04, FR-07)
| ID | Description | Expected result |
|---|---|---|
| UT-CFL-01 | Light workload | No conflicts |
| UT-CFL-02 | 10 h task due tomorrow, 2 h/day | OVERLOADED_DAY, INSUFFICIENT_TIME, OVERLOADED_PERIOD |
| UT-CFL-03 | Three tasks on consecutive days vs spread out | CLUSTERED_DEADLINES only for the first set |
| UT-CFL-04 | Prerequisite due after dependent | DEPENDENCY_DEADLINE |
| UT-CFL-05 | Prerequisite + dependent need 8 h, 6 h available | DEPENDENCY_DEADLINE |
| UT-CFL-06 | Overdue open task; overdue Done task | Only the open task reported |
| UT-ANA-01 | Mixed task list | Completed, pending, overdue, remaining hours, completion % correct |
| UT-ANA-02 | Empty list | All zeros |
| UT-ANA-03 | Mark a task Done | Completion % increases (values are derived) |

## 3.6 Authentication, token validation, authorization (FR-08, FR-09, FR-10)
| ID | Description | Expected result |
|---|---|---|
| UT-AUT-01 | Hash a password | Hash differs from password, starts with `$2`, verifies, salted |
| UT-AUT-02 | Verify against a garbage hash | `False`, no exception |
| UT-AUT-03 | Register then log in | Token issued, stored value is a hash |
| UT-AUT-04 | Wrong password vs unknown user | Same 401 message |
| UT-AUT-05 | Short/invalid username, e-mail, weak/long passwords | Validation error |
| UT-AUT-06 | Duplicate username or e-mail (case-insensitive) | Conflict error |
| UT-AUT-07 | Deactivated user logs in | Forbidden |
| UT-JWT-01 | Create token with 30 min expiry | Claims `sub`, `role`, `iat`, `exp`; exp - iat = 1800 s |
| UT-TOK-01 | Token None, "", "   " | Rejected, reason `missing` |
| UT-TOK-02 | Malformed strings | Rejected |
| UT-TOK-03 | Token expired one hour ago | Rejected, reason `expired` |
| UT-TOK-04 | Token signed with another secret | Rejected |
| UT-TOK-05 | `alg: none`; token without `role` | Rejected |
| UT-TOK-06 | Payload swapped, signature kept | Rejected |
| UT-AZN-01 | Student role checked against admin requirement | Forbidden |
| UT-AZN-02 | Token of deactivated / non-existent user | Unauthorized |

# 4. Integration test cases

## 4.1 Authentication flow and access control (FR-08 to FR-10)
| ID | Description | Expected result |
|---|---|---|
| IT-AUT-01 | Register, log in, decode token, call `/auth/me` and `/courses` | 201, 200, claims present, no password hash in response |
| IT-AUT-02 | Duplicate registration; wrong password; weak password; missing field | 409; 401 without leaking the user name; 422; 422 |
| IT-AUT-03 | Call 9 protected routes without a token | All 401 |
| IT-AUT-04 | Expired token | 401 "expired" |
| IT-AUT-05 | Tampered payload; forged token signed with attacker key claiming admin | 401; no stack trace in body |
| IT-AUT-06 | Malformed Authorization headers (`garbage`, `Basic abc`, `Bearer`, `Bearer a.b.c`) | 401 |
| IT-AZN-01 | Student calls admin endpoints | 403 |
| IT-AZN-02 | Admin reads stats and users; calls `/courses`, `/tasks` | Aggregates only, no hashes; student endpoints 403 |
| IT-AZN-03 | Admin deactivates a student; admin deactivates self | Student token 401, login 403; self-deactivation 422 |

## 4.2 Data isolation (NFR-08)
| ID | Description | Expected result |
|---|---|---|
| IT-ISO-01 | User A creates a task; A reads it; B reads, lists, updates, deletes | A: 200; B: 404 / empty list / 404 / 404; data unchanged |
| IT-ISO-02 | B reads, edits, deletes A's course, creates task in it | 404 for all; A still has the course |
| IT-ISO-03 | B creates dependencies to/from A's task | 404; A has no dependencies |
| IT-ISO-04 | A has 3 heavy tasks; B requests analytics, conflicts, schedule, workload | B sees zeros / empty results |
| IT-ISO-05 | A's availability; B reads it; B requests A's task and checks error text | B sees defaults; error text does not contain A's data |

## 4.3 Workflows (FR-01 to FR-07)
| ID | Description | Expected result |
|---|---|---|
| IT-TSK-01 | Create task, calculate priority, save, retrieve | Priority present; persisted fields equal input; same score on re-read; appears in ranked list |
| IT-TSK-02 | Update task; send 8 invalid updates; delete | Valid update stored; all invalid rejected with 422; deleted task gives 404 |
| IT-TSK-03 | Course CRUD, duplicate code, empty name, delete course | Code upper-cased; 409; 422; tasks removed with course |
| IT-DEP-01 | Prerequisite/dependent: complete dependent first, then prerequisite, then dependent; reopen prerequisite | 409 naming the prerequisite; 200; 200; 409 |
| IT-DEP-02 | Self, circular and duplicate dependencies; remove edge and retry | 422; 422; 422; 204 then 201 |
| IT-SCH-01 | Generate schedule with a dependency, 3 h/day | Daily total <= 3 h; hours equal effort; deadlines respected; prerequisite first; no unschedulable |
| IT-SCH-02 | 40 h task due in 2 days, 1 h/day | Reported unschedulable; <= 3 h planned |
| IT-SCH-03 | Session length 1 h, 0 h on today, invalid inputs, delete override | Sessions <= 1 h; nothing today; 422 / 422 / 422; 204 then 404 |
| IT-ANA-01 | Overloaded week with overdue and done tasks; complete a task | Workload overloaded; OVERDUE/OVERLOADED_DAY/INSUFFICIENT_TIME found; analytics change; invalid period 422 |
| IT-SEC-01 | Inspect settings during a test | Database path is the temp file, not `planner.db` |
| IT-SEED-01 | Seed temporary DB | 2 students; 6-7 courses each; 8-12 tasks per course; no Done task with open prerequisite; 1 admin; hashes are bcrypt |
| IT-SEED-02 | Log in as seeded student and schedule | Login 200; > 40 tasks; schedule contains allocations |

# 5. Security and access-control test matrix

| Threat | Test IDs |
|---|---|
| Plaintext password storage | UT-AUT-01, UT-AUT-03, IT-SEED-01 |
| Account enumeration | UT-AUT-04, IT-AUT-02 |
| Missing token | UT-TOK-01, IT-AUT-03 |
| Malformed token / header | UT-TOK-02, IT-AUT-06 |
| Expired token | UT-TOK-03, IT-AUT-04 |
| Invalid signature / tampering / forged admin | UT-TOK-04, UT-TOK-06, IT-AUT-05 |
| `alg: none`, missing claims | UT-TOK-05 |
| Privilege escalation (student to admin) | IT-AZN-01, UT-AZN-01 |
| Admin reading private data | IT-AZN-02 |
| Cross-user read/update/delete | IT-ISO-01, IT-ISO-02, IT-ISO-03 |
| Leakage through analytics, conflicts, schedule, errors | IT-ISO-04, IT-ISO-05 |
| Use of token after deactivation | UT-AZN-02, IT-AZN-03 |
| Test data touching the demo database | IT-SEC-01 |

# 6. Continuous integration

Workflow `.github/workflows/ci.yml` runs on every **push** and **pull request** (and manually via *workflow_dispatch*). Steps: checkout, set up Python 3.12, install `requirements.txt`, run `pytest --cov=app --junitxml=junit.xml`, upload the report. The environment contains `JWT_SECRET: ci-test-secret-not-real-...` (test-only) and a temporary `PLANNER_DB` path; no real secret exists in the repository (`.env` and `.jwt_secret` are git-ignored).

**Evidence supplied**

| Evidence | Location |
|---|---|
| Local passing run (all tests, coverage) | `docs/ci_evidence/passing_run.txt` |
| Deliberately failing test output (red build) | `docs/ci_evidence/demo_failure_output.txt` (test `tests/demo_failure/test_demo_fail.py`) |
| GitHub Actions run | **Team to add:** push to GitHub, open *Actions > CI*, and paste a screenshot of the green run and of a manual run with *run_demo_failure* ticked into `docs/ci_evidence/` |

# 7. Execution results

The complete, automatically generated list of executed tests follows (also saved as `docs/test_results.md`). Parametrised tests appear once per parameter set.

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

# 8. UI verification

The Streamlit front end was exercised with Streamlit's `AppTest` harness against a live backend and the seeded database: the login page, a failed login (error message shown), a successful login (token stored, navigation shown), the entry point as student and as administrator, and each student page (Dashboard, Tasks, Courses, Planner, Schedule with *Generate schedule* clicked, Progress, Availability) and the Administration page rendered without exceptions.

Manual walkthrough checklist for the demonstration (tick during the demo):

| # | Step | Expected |
|---|---|---|
| 1 | Sign in as `student1` | Dashboard with KPI cards, top-five list, three charts |
| 2 | Tasks: search, filter by course/priority, add a task | New task appears with a priority badge and a confirmation toast |
| 3 | Mark a task with an open prerequisite as done | Error naming the prerequisite |
| 4 | Planner: choose Day, Week, Custom | KPIs and chart update; overloaded days named; heat-map shown |
| 5 | Schedule: Generate schedule | Agenda by day, "Could not be scheduled" section if needed, CSV download |
| 6 | Log out, press browser Back | Sign-in page; no data visible |
| 7 | Sign in as `admin` | Administration page only; no task data |
| 8 | Wait for token expiry (set `JWT_EXPIRE_MINUTES=1`) | "Session expired" message and sign-in page |

# 9. Requirements-to-test traceability matrix

| Requirement | Design element (SDS) | Implementation module | Test cases |
|---|---|---|---|
| FR-01 | 3, 5, 6.2 | `task_service`, `course_repo`, `task_repo`, `ui/views/tasks.py`, `courses.py` | IT-TSK-01, IT-TSK-02, IT-TSK-03, IT-SEED-01 |
| FR-02 | 7.1 | `priority_service` | UT-PRI-01 to UT-PRI-12, IT-TSK-01 |
| FR-03 | 7.2 | `workload_service` | UT-WRK-01 to UT-WRK-09, IT-ANA-01 |
| FR-04 | 7.3 | `conflict_service` | UT-CFL-01 to UT-CFL-06, IT-ANA-01 |
| FR-05 | 7.4 | `scheduler_service` | UT-SCH-01 to UT-SCH-14, IT-SCH-01 to IT-SCH-03, IT-SEED-02 |
| FR-06 | 7.5 | `dependency_service`, `task_service` | UT-DEP-01 to UT-DEP-07, IT-DEP-01, IT-DEP-02 |
| FR-07 | 3 | `analytics_service` | UT-ANA-01 to UT-ANA-03, IT-ANA-01 |
| FR-08 | 6.1 | `auth_service`, `core/security.py` | UT-AUT-01 to UT-AUT-07, IT-AUT-01, IT-AUT-02 |
| FR-09 | 6.1 | `core/security.py`, `api/deps.py` | UT-JWT-01, UT-TOK-01 to UT-TOK-06, IT-AUT-03 to IT-AUT-06 |
| FR-10 | 6.2, 9 | `api/deps.py`, `ui/app.py`, `ui/views/*` | UT-AZN-01, IT-AZN-01 to IT-AZN-03, UI walkthrough 1, 7 |
| FR-11 | 6.3 | `ui/components/api_client.py`, `ui/app.py` | IT-AUT-04 (server side), UI walkthrough 6, 8 |
| NFR-01 | 9 | `ui/views/*`, `ui/styles/custom.css` | UI walkthrough 1 to 8 |
| NFR-02 | 2 | package layout | code review; all unit tests run without a database |
| NFR-03 | 2, 3 | `app/services/*` | UT-PRI, UT-WRK, UT-DEP, UT-SCH, UT-CFL, UT-ANA (no DB access) |
| NFR-04 | 7 | validation in services and API | UT-PRI-04 to 06, UT-WRK-04/05/08, UT-SCH-08/13, IT-TSK-02, IT-AUT-02 |
| NFR-05 | 5 | schema constraints, `dependency_service` | UT-DEP-07, IT-DEP-01, IT-SEED-01 |
| NFR-06 | README | `run_app.py`, `requirements.txt`, CI install step | CI workflow (clean install) |
| NFR-07 | this table | - | this document |
| NFR-08 | 6.2 | `repositories/*`, `task_service` | IT-ISO-01 to IT-ISO-05, IT-AZN-02 |
| NFR-09 | 6 | `core/security.py`, CI configuration | UT-AUT-01, UT-AUT-04, UT-TOK-01 to UT-TOK-06, IT-SEC-01 |
