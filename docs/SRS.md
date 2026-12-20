---
title: "Software Requirements Specification (SRS)"
subtitle: "Academic Workload Planner - CSC3109 Introduction to Software Engineering"
---

**Institution:** SZABIST University Larkana, Department of Computer Science  
**Instructor:** Abdul Muqtadar  
**Team members:** Vinesh Kumar (2412194), Shaheer Ahmed (2412187), Susheel Kumar (2412189)  
**Version:** 1.0 &nbsp; **Date:** 20 December 2026

# 1. Introduction

## 1.1 Purpose
This document specifies the requirements of the *Academic Workload Planner*, a locally executed, multi-user application that helps a student plan, prioritise, schedule and monitor academic work (assignments, quizzes, examinations, projects and presentations) across several courses.

## 1.2 Problem statement
Recording tasks alone does not tell a student what to do first, whether the workload is realistic, or where deadlines collide. The system must turn user-entered courses, tasks, deadlines, estimated effort, importance, task dependencies and daily study availability into priorities, workload analysis, conflict warnings, a feasible study schedule and progress indicators.

## 1.3 Scope
**In scope:** multi-user planning application; local execution with SQLite; JWT authentication and authorization; user-entered courses, tasks, deadlines, effort, importance, dependencies and daily availability; priority calculation, workload analysis, deadline/conflict detection, schedule recommendation and progress analytics; automated tests and a GitHub Actions CI workflow.

**Out of scope:** CI/CD deployment pipeline, cloud deployment, third-party API integration, advanced AI/ML models, mobile or public web application, a polished commercial product.

## 1.4 Definitions
| Term | Meaning |
|---|---|
| SAPI | Slack-Adjusted Priority Index, the priority score (0-100) defined in the SDS |
| Capacity | Study hours a user has available on a given day |
| Remaining effort | Estimated effort minus hours already done (0 for completed tasks) |
| Prerequisite | A task that must be completed before a dependent task can be completed |
| JWT | JSON Web Token (signed, with `sub`, `role`, `iat`, `exp` claims) |

# 2. Stakeholders

| Stakeholder | Interest |
|---|---|
| Student (primary user) | Wants to know what to work on first and whether the plan is realistic |
| Administrator | Maintains accounts; needs aggregate usage figures but no access to private academic data |
| Course instructor / evaluator | Verifies that the engineering process, requirements, design, tests and CI are sound |
| Development team (3 members) | Builds, tests and maintains the system with shared responsibility |

# 3. User roles

| Role | Permissions |
|---|---|
| Student | Register, log in/out; full CRUD on **own** courses, tasks, dependencies, availability and preferences; view own priorities, workload, conflicts, schedule and analytics |
| Administrator | Log in/out; view user list (no password hashes) and aggregate statistics; activate/deactivate other accounts. **Cannot** read or modify any student's courses or tasks |
| Anonymous | Register and log in only |

# 4. Assumptions, constraints and dependencies

1. The application runs on one student's computer; SQLite is the database.
2. Dates are calendar dates (no time of day); "today" is the system date.
3. Estimated effort is entered in hours; importance is an integer from 1 (minor) to 5 (critical).
4. Study availability is configured per weekday and may be overridden for individual dates.
5. Python 3.11+, FastAPI, Streamlit, SQLite, bcrypt and PyJWT are used (technical constraint of the course brief: Streamlit UI, JWT).
6. Demo data (two students with 6-7 courses and 8-12 tasks per course) is supplied for demonstration only; users can enter their own data.
7. Automated tests use isolated temporary databases and a test-only JWT secret.

# 5. Use cases and user stories

| ID | Actor | Use case / user story | Related FR |
|---|---|---|---|
| UC-01 | Anonymous | As a new student I want to create an account so that my data is stored privately | FR-08 |
| UC-02 | Student | As a student I want to log in and receive a session token so that I can use protected features | FR-08, FR-09 |
| UC-03 | Student | As a student I want to add, edit and delete courses | FR-01 |
| UC-04 | Student | As a student I want to add, edit, complete and delete tasks with deadline, importance and effort | FR-01 |
| UC-05 | Student | As a student I want tasks ranked by priority so that I know what to do first | FR-02 |
| UC-06 | Student | As a student I want to compare my workload for a day or week with my available hours | FR-03 |
| UC-07 | Student | As a student I want to be warned about overloaded days, clustered deadlines and impossible deadlines | FR-04 |
| UC-08 | Student | As a student I want a suggested study schedule and to see which work could not be scheduled | FR-05 |
| UC-09 | Student | As a student I want to declare prerequisites so that I cannot finish a task before the tasks it depends on | FR-06 |
| UC-10 | Student | As a student I want progress indicators (completed, pending, overdue, remaining hours, completion %) | FR-07 |
| UC-11 | Student | As a student I want to log out so that nobody else can use my session | FR-11 |
| UC-12 | Administrator | As an administrator I want to see user counts and deactivate an account | FR-10, NFR-08 |

# 6. Functional requirements

Priority key: **M** = mandatory.

| ID | Requirement | Acceptance criteria |
|---|---|---|
| **FR-01** Task and course management (M) | The system shall allow a user to create, read, update and delete courses (name, code) and tasks (title, course, due date, importance 1-5, estimated effort > 0 h, status Todo / In Progress / Done, hours done). | Valid input is stored and retrievable; invalid importance, effort, date, status or empty title is rejected with a clear message; course codes are unique per user; deleting a course removes its tasks. |
| **FR-02** Smart priority management (M) | The system shall calculate a priority score from urgency (U), importance (I) and estimated effort (E) using the documented SAPI model and present tasks in descending order of priority. | Score is within 0-100; Done tasks score 0; overdue tasks have maximum urgency; importance outside 1-5, negative effort or non-positive capacity is rejected; list is ordered by score. |
| **FR-03** Workload analysis (M) | The system shall compute total estimated work for a selected day, week or custom period, compare it with available study hours and identify overloaded days or periods. | Totals are correct for known inputs; empty task list gives 0; zero available hours with work is reported as overloaded; period end before start is rejected. |
| **FR-04** Deadline and conflict detection (M) | The system shall detect: overdue tasks, overloaded days, overloaded periods, tasks with insufficient preparation time, three or more tasks due within 48 h, and dependencies that cannot finish before the dependent task's deadline. | Each condition is reported with severity, explanation and suggestion; no conflict is reported for a light workload. |
| **FR-05** Study schedule generation (M) | The system shall generate a schedule by a documented heuristic that considers deadlines, priority, remaining effort, dependencies and daily capacity. | No day exceeds its capacity; no task receives more than its remaining effort; nothing is scheduled after a due date; prerequisites are finished first; tasks that cannot be scheduled are reported with a reason. |
| **FR-06** Task dependencies (M) | A task may depend on one or more prerequisite tasks. A dependent task cannot be completed while a prerequisite is incomplete. Self-dependencies and circular dependencies are rejected. | Attempting completion with open prerequisites fails; completion succeeds when all are Done; self/circular/duplicate dependency fails; a finished prerequisite cannot be reopened while a dependent is Done. |
| **FR-07** Progress analytics (M) | The system shall show completed, pending, in-progress and overdue task counts, remaining estimated workload and completion percentage, derived from stored data. | Values change when task data changes; no hard-coded values; empty data gives zeros. |
| **FR-08** Account registration and login (M) | A user can register and log in. Input is validated, duplicate usernames/emails are prevented and passwords are stored only as bcrypt hashes. | Username 3-30 chars; valid email; password >= 8 chars with a letter and a digit; duplicates rejected (case-insensitive); wrong credentials give one generic error; no plaintext password is stored. |
| **FR-09** JWT authentication (M) | After login the system shall issue a signed JWT with claims `sub`, `role`, `iat`, `exp`. Protected requests validate signature, expiry and claims; missing, malformed, expired and invalid tokens are rejected safely. | HTTP 401 without stack traces for each invalid-token class; `alg: none` and forged tokens are rejected; the user's current role and active flag are re-read from the database. |
| **FR-10** Multiple Streamlit dashboards (M) | Distinct pages for authentication and each workflow; navigation depends on role; all data and actions are protected by backend authorization. | Student sees Dashboard, Tasks, Courses, Planner, Schedule, Progress, Availability; administrator sees Administration only; direct API calls with the wrong role return 403. |
| **FR-11** Logout and session handling (M) | The UI shall provide logout that clears the locally held token and user; token lifetime is configurable (default 60 min); an expired token returns the user to the login page. | After logout no protected page is reachable without logging in; expired token shows a "session expired" message and the login form. |

# 7. Non-functional requirements

| ID | Requirement | Verification |
|---|---|---|
| **NFR-01** Usability | Core workflows are understandable without specialist knowledge: plain-language labels, empty states with next steps, confirmation before destructive actions, explanatory help on priority and scheduling. | UI walkthrough (STS section 8) |
| **NFR-02** Maintainability | Presentation (Streamlit), API, business services and data access are separate layers with one-way dependencies. | Code review; SDS section 2 |
| **NFR-03** Modularity | Priority, workload, dependency validation, scheduling, conflicts and analytics are separate, pure, independently testable modules. | Unit tests with no database |
| **NFR-04** Reliability | All inputs are validated; missing, invalid, boundary and conflicting data are handled with clear errors, never an unhandled exception. | Boundary/negative unit and integration tests |
| **NFR-05** Data integrity | Foreign keys are enforced; check constraints protect importance, effort and status; task relationships and status rules are preserved. | Schema constraints; IT-DEP-01/02 |
| **NFR-06** Portability | The application runs locally on a clean environment using documented commands (`pip install -r requirements.txt`, `python run_app.py`). | README; CI installs from scratch |
| **NFR-07** Traceability | Each requirement maps to a design element, code module and test case. | STS section 9 |
| **NFR-08** Privacy | One user's data is never exposed to another through dashboards, queries, exports, errors or analytics. Administrators see aggregates only. | IT-ISO-01 to IT-ISO-05, IT-AZN-02 |
| **NFR-09** Security | bcrypt password hashing, signed expiring tokens, generic login errors, no secrets in the repository. | UT-AUT, UT-TOK, CI configuration |

# 8. Authentication, authorization and data-isolation requirements

1. **AA-01** Passwords shall be hashed with bcrypt (salted); plaintext passwords shall never be stored or logged.
2. **AA-02** Every endpoint except `/auth/register`, `/auth/login` and `/health` shall require a valid bearer token.
3. **AA-03** Role checks shall be enforced in the backend (`require_student`, `require_admin`); hiding a page in the UI is not an authorization mechanism.
4. **AA-04** Every repository query on user-owned data shall include the owner's `user_id`; a request for another user's record shall be answered as *not found* (404) so that the existence of the record is not revealed.
5. **AA-05** Creating a task in, or a dependency to, a record owned by another user shall be rejected.
6. **AA-06** A deactivated account's existing tokens shall stop working immediately.
7. **AA-07** The JWT secret shall come from configuration (environment variable or a generated, git-ignored file); CI uses a test-only value.
8. **AA-08** Error messages shall not contain stack traces, SQL, other users' data or hints that distinguish an unknown user from a wrong password.

# 9. Data requirements

*User-provided:* courses (name, code); tasks (title, course, due date, importance, estimated effort, status, hours done); dependencies; availability per weekday and per date; preferences (session length, optional maximum hours per course per day).  
*System-derived:* priority scores and ordering; daily/weekly workload and overload flags; detected conflicts; suggested allocations and unschedulable list; completion percentage, overdue count and pending workload.

# 10. Acceptance criteria (system level)

1. All mandatory requirements FR-01 to FR-11 and NFR-01 to NFR-09 are demonstrated by passing automated tests or the documented walkthrough.
2. The seeded database contains two students, each with 6-7 courses and 8-12 tasks per course, plus one administrator.
3. A new clean machine can run the application by following the README only.
4. The GitHub Actions workflow installs dependencies and runs all tests on every push and pull request using a test-only JWT secret.
5. No test reads or modifies the demonstration database.
