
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
