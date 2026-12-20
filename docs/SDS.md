---
title: "Software Design Specification (SDS)"
subtitle: "Academic Workload Planner - CSC3109 Introduction to Software Engineering"
---

**Institution:** SZABIST University Larkana, Department of Computer Science  
**Instructor:** Abdul Muqtadar  
**Team members:** Vinesh Kumar (2412194), Shaheer Ahmed (2412187), Susheel Kumar (2412189)  
**Version:** 1.0 &nbsp; **Date:** 20 December 2026

# 1. Overview

The system realises the requirements of the SRS as a layered application: a Streamlit user interface calls a protected FastAPI backend, which delegates to business services and repositories backed by SQLite.

# 2. Architecture

![Layered architecture](diagrams/architecture.png){width=100%}

| Layer | Package | Responsibility | Must not |
|---|---|---|---|
| Presentation | `ui/` | Streamlit pages, theming, API client, token held in `st.session_state` | access the database or implement business rules |
| API | `app/api/` | HTTP routing, request validation (Pydantic), mapping service errors to status codes, JWT dependency | contain business logic |
| Services | `app/services/` | All business rules. Priority, workload, dependency, scheduling, conflicts and analytics are **pure functions** (no I/O). `task_service` and `auth_service` orchestrate and enforce ownership | import FastAPI or Streamlit |
| Data access | `app/repositories/`, `app/db/` | SQL only. Every query on user-owned data includes `user_id` | apply business rules |
| Core | `app/core/` | Configuration, bcrypt/JWT helpers, error types | - |

**Design decision D1 - separate API from UI.** The brief recommends that Streamlit call protected endpoints. Keeping authorization in the backend means that hiding or showing a page can never be the only protection (FR-10, FR-11).

# 3. Module responsibilities

| Module | Responsibility | Requirements |
|---|---|---|
| `core/security.py` | bcrypt hashing/verification; create and decode HS256 JWT; classify failures (missing, malformed, expired, invalid) | FR-08, FR-09 |
| `services/auth_service.py` | registration validation, login, token to current user, role check | FR-08, FR-09, FR-10 |
| `services/task_service.py` | course/task CRUD with ownership, status rules, dependency orchestration, planning context loading | FR-01, FR-06, NFR-05, NFR-08 |
| `services/priority_service.py` | SAPI score, label, ranking | FR-02 |
| `services/workload_service.py` | availability profile, daily load, period workload | FR-03 |
| `services/conflict_service.py` | six conflict detectors | FR-04 |
| `services/dependency_service.py` | self/duplicate/cycle detection, completion and reopen rules | FR-06 |
| `services/scheduler_service.py` | schedule heuristic | FR-05 |
| `services/analytics_service.py` | progress indicators | FR-07 |
| `repositories/*` | persistence scoped by user | NFR-02, NFR-08 |
| `api/deps.py` | `get_current_user`, `require_student`, `require_admin` | FR-09, FR-10 |
| `ui/views/*` | dashboards: auth, dashboard, tasks, courses, planner, schedule, progress, availability, admin | FR-10, FR-11, NFR-01 |

# 4. UML diagrams

## 4.1 Use-case diagram
![Use cases](diagrams/usecase.png){width=100%}

## 4.2 Class / module diagram
The business logic is functional; domain data is carried by `TaskItem` and `AvailabilityProfile`.

![Class diagram](diagrams/class.png){width=100%}

## 4.3 Sequence diagrams
![Authentication and authenticated request](diagrams/seq_auth.png){width=100%}

![Creating a task](diagrams/seq_task.png){width=100%}

![Generating a schedule](diagrams/seq_schedule.png){width=100%}

# 5. Database design

![Entity-relationship model](diagrams/er.png){width=100%}

* SQLite with `PRAGMA foreign_keys = ON`. Deleting a user cascades to courses, tasks, dependencies and availability; deleting a course cascades to its tasks.
* `CHECK` constraints: importance 1-5, effort > 0, hours_done >= 0, status in (Todo, In Progress, Done), hours 0-24, `task_id <> prerequisite_id`.
* `UNIQUE(user_id, code)` on courses; `UNIQUE` (case-insensitive) username and email.
* Availability: a date override wins over the weekday default; a missing weekday means 0 hours.

# 6. Authentication and authorization design

## 6.1 Authentication
1. `POST /auth/register` validates input (username 3-30 chars, e-mail pattern, password >= 8 chars with letter and digit, <= 72 bytes for bcrypt), rejects duplicates and stores a salted bcrypt hash.
2. `POST /auth/login` verifies the password. Unknown user and wrong password return the same 401 message. Deactivated accounts return 403.
3. The issued HS256 JWT contains: `sub` (user id), `role`, `iat`, `exp` (default lifetime 60 minutes, `JWT_EXPIRE_MINUTES`).
4. For each protected request `authenticate_token` verifies signature, expiry and the presence of all required claims; it then **reloads the user from the database**, so role changes and deactivation take effect immediately.
5. Failure classes (missing, malformed, expired, invalid signature, `alg: none`, missing claims) produce HTTP 401 with a short message and a `WWW-Authenticate: Bearer` header; no internal details are returned.

## 6.2 Authorization and data ownership
* **Role checks:** `require_student` and `require_admin` dependencies (403 for the wrong role). Administrators cannot call student endpoints.
* **Ownership checks:** all repository functions take `user_id` and filter on it; services check parent ownership before child creation (a task can only be created in the caller's own course; a dependency only between the caller's own tasks). A foreign id is answered with **404**, which does not reveal that the record exists.

![Ownership check sequence](diagrams/seq_authz.png){width=100%}

## 6.3 Session handling in the UI
The token is kept only in `st.session_state`. Logout deletes token, user and cached schedule. The UI decodes the `exp` claim (convenience only; the server stays authoritative) and on expiry or on any 401 clears state and shows the login page with a "session expired" message.

# 7. Key algorithms

## 7.1 Priority - Slack-Adjusted Priority Index (SAPI)
For a task with due date *d*, today *t*, importance *I* (1-5), remaining effort *E* (hours), average daily capacity *C* (hours/day, at least 0.5) and *n* open tasks that directly depend on it:

| Step | Formula | Meaning |
|---|---|---|
| Required days | R = E / C | days of work the task needs |
| Days left | D = d - t | |
| Slack | S = D - R | negative slack means the task is already at risk |
| Urgency U | U = 1 / (1 + e^(0.9 S)); U = 1 if D < 0 | sigmoid in (0,1); U >= 0.5 when S <= 0 |
| Importance weight W | W = 0.4 + 0.15 I | 0.55 ... 1.15 |
| Effort factor F | F = 1 + 0.12 ln(1 + E) | gentle early-start boost for large tasks |
| Dependency boost B | B = 1 + 0.1 min(n, 5) | tasks that block others rise |
| **Score** | **SAPI = clamp(100 · U · W · F · B, 0, 100)**, rounded to 1 decimal | Done tasks score 0 |

Labels: **Critical** >= 75, **High** 50-74.9, **Medium** 25-49.9, **Low** < 25. Invalid inputs (importance outside 1-5 or non-integer, negative effort, capacity <= 0) raise `ValueError`. All constants are in `app/core/config.py`.

**Worked example 1.** Due in 4 days, I = 4, E = 6 h, C = 3 h/day: R = 2, S = 2, U = 1/(1+e^1.8) = 0.1419, W = 1.0, F = 1 + 0.12 ln 7 = 1.2335, B = 1. SAPI = 100 x 0.1419 x 1.0 x 1.2335 = **17.5 (Low)**.

**Worked example 2.** Due tomorrow, I = 4, E = 4 h, C = 3: R = 1.333, S = -0.333, U = 1/(1+e^-0.3) = 0.5744, W = 1.0, F = 1 + 0.12 ln 5 = 1.1931. SAPI = **68.5 (High)**.

**Rationale (D2).** The score is driven by *slack* (time left minus time needed) rather than by the deadline alone, so a large task due in a week can outrank a small task due tomorrow. A sigmoid keeps urgency bounded and smooth, importance is a multiplicative weight, and the dependency boost rewards unblocking other work.

## 7.2 Workload analysis ("even-spread" model)
The remaining effort of every unfinished task is spread evenly over the days from today to its due date (inclusive); overdue tasks load today. For a selected period the daily loads are summed and compared with capacity per day. A day is overloaded if load > capacity; a period is overloaded if its total exceeds its capacity **or** any day is overloaded. Zero capacity with work present is overloaded with undefined utilisation.

## 7.3 Conflict detection
| Type | Rule |
|---|---|
| OVERDUE | unfinished task with due date before today |
| OVERLOADED_DAY | even-spread load of a day (next 21 days) exceeds that day's capacity |
| INSUFFICIENT_TIME | remaining effort of a task exceeds the total capacity from today to its due date |
| OVERLOADED_PERIOD | cumulative remaining effort due up to a deadline exceeds cumulative capacity (reported when the shortfall grows) |
| CLUSTERED_DEADLINES | three or more tasks with due dates within 48 h (2 days) of each other |
| DEPENDENCY_DEADLINE | prerequisite due after its dependent, or prerequisite + dependent effort exceeds capacity before the dependent's deadline |

## 7.4 Schedule generation - "Priority-first, deadline-aware greedy fill"
![Scheduler flow](diagrams/scheduler_flow.png){width=70%}

1. Consider unfinished tasks with remaining effort; overdue tasks are reported as unschedulable.
2. Iterate day by day from today to the latest deadline. For every free slot, choose among *eligible* tasks the one with the highest SAPI computed for that day (ties: earlier due date, lower id). Eligible: due date not passed, all prerequisites finished (done, or completely scheduled earlier), and the optional per-course daily limit not reached.
3. Allocate `min(session length, remaining effort, capacity left, course limit left)`.
4. After the last day, every task with remaining effort is returned in `unschedulable` with a reason: overdue, blocked by an unschedulable prerequisite, or "short by X h before its deadline".

Guarantees (tested): no day exceeds capacity; no task exceeds its remaining effort; nothing after a due date; prerequisites first; nothing silently dropped; deterministic output. **D3:** a greedy heuristic is not optimal (it can fail to find a feasible plan that exists), but it is simple, explainable to students and its limits are visible through the unschedulable report.

## 7.5 Dependency validation
Adding "T depends on P" is rejected if T = P, if the edge exists, or if T is reachable from P through existing prerequisites (iterative depth-first search). Marking T Done requires every prerequisite to be Done; reopening P is rejected while a dependent is Done (keeps the status invariant, NFR-05).

# 8. API summary

| Method and path | Role | Purpose |
|---|---|---|
| POST `/auth/register`, `/auth/login`; GET `/auth/me` | public / any | account and identity |
| GET/POST `/courses`; PUT/DELETE `/courses/{id}` | student | FR-01 |
| GET/POST `/tasks`; GET/PUT/DELETE `/tasks/{id}` | student | FR-01, FR-02 (list is priority-ranked) |
| GET `/dependencies`; POST/DELETE `/tasks/{id}/dependencies[/{pid}]` | student | FR-06 |
| GET `/workload?start&end`, GET `/conflicts`, POST `/schedule`, GET `/analytics` | student | FR-03, FR-04, FR-05, FR-07 |
| GET `/availability`; PUT `/availability/weekday/{n}`, `/availability/date/{day}`; DELETE date; PUT `/preferences` | student | availability and preferences |
| GET `/admin/users`, `/admin/stats`; POST `/admin/users/{id}/(de)activate` | admin | FR-10 |

Status codes: 201 created, 204 deleted, 401 authentication failure, 403 wrong role or deactivated, 404 not found *or not yours*, 409 rule conflict (duplicate, dependency blocks completion), 422 invalid input.

# 9. User-interface design

Design principles: plain language, sentence-case labels, one clear primary action per screen, empty states that say what to do next, confirmation before destructive actions, colour never used alone (badges carry text), responsive wide layout and an optional dark mode. Pages: Sign in / Create account; Dashboard (KPI cards, top-five priorities, workload-vs-capacity chart, status donut, progress by course); Tasks (search and filters, priority badges, add-task dialog, edit, prerequisites, delete); Courses; Planner (workload for day/week/custom, four-week heat-map, conflict cards, dependency graph); Schedule (generate, agenda, "could not be scheduled", CSV export); Progress; Availability (weekly hours, special dates, preferences); Administration.

# 10. Requirements-to-design traceability

| Requirement | Design element |
|---|---|
| FR-01 | `task_service` CRUD, `course_repo`, `task_repo`, UI Tasks/Courses |
| FR-02 | `priority_service` (section 7.1) |
| FR-03 | `workload_service` (7.2) |
| FR-04 | `conflict_service` (7.3) |
| FR-05 | `scheduler_service` (7.4) |
| FR-06 | `dependency_service` (7.5), `task_service.add_dependency/update_task` |
| FR-07 | `analytics_service` |
| FR-08, FR-09 | `auth_service`, `core/security.py`, section 6.1 |
| FR-10 | `api/deps.py` role dependencies, `ui/app.py` role-based navigation |
| FR-11 | `ui/components/api_client.logout`, `token_expired`, section 6.3 |
| NFR-02/03 | section 2 layering; pure service modules |
| NFR-05 | CHECK/FK constraints, `dependency_service.validate_reopen` |
| NFR-08 | `user_id`-scoped repositories, 404 policy, admin aggregates only |
