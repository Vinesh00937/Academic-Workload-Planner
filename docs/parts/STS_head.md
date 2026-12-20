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
