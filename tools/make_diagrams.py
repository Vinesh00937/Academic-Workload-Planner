"""Generate UML/ER/architecture diagrams (PNG) into docs/diagrams. Needs graphviz 'dot' + matplotlib."""
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parents[1] / "docs" / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)


def dot(name: str, src: str) -> None:
    subprocess.run(["dot", "-Tpng", "-Gdpi=130", "-o", str(OUT / f"{name}.png")], input=src.encode(), check=True)


STYLE = 'fontname="Helvetica"; node [fontname="Helvetica", fontsize=11]; edge [fontname="Helvetica", fontsize=10];'

dot("architecture", f"""digraph G {{ {STYLE} rankdir=TB; compound=true;
 node [shape=box, style="rounded,filled", fillcolor="#EAF1FB", color="#1F3A5F"];
 subgraph cluster_ui {{ label="Presentation layer (Streamlit)"; style=rounded; color="#14877A";
   ui [label="Login / Register\\nDashboard, Tasks, Courses\\nPlanner, Schedule, Progress\\nAvailability, Admin"]; client [label="api_client\\n(stores JWT in session state)"]; ui -> client; }}
 subgraph cluster_api {{ label="API layer (FastAPI)"; style=rounded; color="#14877A";
   routes [label="Routers\\n(thin controllers)"]; deps [label="deps: get_current_user\\nrequire_student / require_admin"]; routes -> deps [dir=back]; }}
 subgraph cluster_svc {{ label="Application / business services (pure logic)"; style=rounded; color="#14877A";
   auth [label="auth_service"]; task [label="task_service\\n(ownership + orchestration)"];
   pri [label="priority_service\\n(SAPI)"]; wl [label="workload_service"]; dep [label="dependency_service"];
   sch [label="scheduler_service"]; con [label="conflict_service"]; ana [label="analytics_service"]; }}
 subgraph cluster_data {{ label="Data-access layer"; style=rounded; color="#14877A";
   repos [label="repositories\\n(every query filtered by user_id)"]; db [shape=cylinder, label="SQLite"]; repos -> db; }}
 sec [label="core.security\\nbcrypt + JWT (HS256)", fillcolor="#FFF3D6"];
 client -> routes [label="HTTPS/JSON + Bearer token"];
 routes -> auth; routes -> task; deps -> auth;
 task -> pri; task -> wl; task -> dep; task -> sch; task -> con; task -> ana;
 task -> repos; auth -> repos; auth -> sec; deps -> sec [style=dashed];
}}""")

dot("usecase", f"""digraph G {{ {STYLE} rankdir=LR;
 node [shape=ellipse, style=filled, fillcolor="#EAF1FB", color="#1F3A5F"];
 student [shape=box, label="Student", fillcolor="#DDF0EA"]; admin [shape=box, label="Administrator", fillcolor="#FFF3D6"];
 subgraph cluster_s {{ label="Academic Workload Planner"; style=rounded;
  uc1 [label="Register / Log in / Log out"]; uc2 [label="Manage courses (CRUD)"]; uc3 [label="Manage tasks (CRUD)"];
  uc4 [label="Define task dependencies"]; uc5 [label="Set study availability\\nand preferences"]; uc6 [label="View ranked priorities"];
  uc7 [label="Analyse workload"]; uc8 [label="View conflicts"]; uc9 [label="Generate study schedule"];
  uc10 [label="View progress analytics"]; uc11 [label="Export schedule (CSV)"]; uc12 [label="View aggregate statistics"]; uc13 [label="Activate / deactivate accounts"]; }}
 student -> {{uc1 uc2 uc3 uc4 uc5 uc6 uc7 uc8 uc9 uc10 uc11}}; admin -> {{uc1 uc12 uc13}};
 uc9 -> uc6 [style=dashed, label="<<include>>"]; uc3 -> uc4 [style=dashed, label="<<extend>>"]; uc3 -> uc6 [style=dashed, label="<<include>>"];
}}""")

dot("class", f"""digraph G {{ {STYLE} rankdir=LR; node [shape=record, style=filled, fillcolor="#F7FAFF", color="#1F3A5F"];
 TaskItem [label="{{TaskItem|+id: int\\l+title: str\\l+course_id: int\\l+due: date\\l+importance: int\\l+effort: float\\l+hours_done: float\\l+status: str\\l|+remaining: float\\l}}"];
 AvailabilityProfile [label="{{AvailabilityProfile|+weekday: dict\\l+dates: dict\\l|+capacity_on(day)\\l+total(start,end)\\l+average(start)\\l}}"];
 priority_service [label="{{«module»\\lpriority_service|+calculate_sapi()\\l+priority_label()\\l+rank_tasks()\\l}}"];
 workload_service [label="{{«module»\\lworkload_service|+daily_load()\\l+workload_for_period()\\l}}"];
 dependency_service [label="{{«module»\\ldependency_service|+validate_new_dependency()\\l+validate_completion()\\l+validate_reopen()\\l+would_create_cycle()\\l}}"];
 scheduler_service [label="{{«module»\\lscheduler_service|+generate_schedule()\\l}}"];
 conflict_service [label="{{«module»\\lconflict_service|+detect_conflicts()\\l}}"];
 analytics_service [label="{{«module»\\lanalytics_service|+compute_progress()\\l}}"];
 task_service [label="{{«module»\\ltask_service|+create_task() / update_task()\\l+add_dependency()\\l+ranked_tasks()\\l+schedule() / workload()\\l}}"];
 auth_service [label="{{«module»\\lauth_service|+register() / login()\\l+authenticate_token()\\l+require_role()\\l}}"];
 security [label="{{«module»\\lsecurity|+hash_password()\\l+verify_password()\\l+create_access_token()\\l+decode_access_token()\\l}}"];
 repositories [label="{{«package»\\lrepositories|user_repo\\lcourse_repo\\ltask_repo\\lavailability_repo\\l}}"];
 ServiceError [label="{{ServiceError|+status_code\\l+message\\l}}"]; Sub [label="ValidationFailed, Unauthorized,\\lForbidden, NotFound, Conflict\\l", shape=box, fillcolor="#FFFFFF"];
 task_service -> priority_service; task_service -> workload_service; task_service -> dependency_service;
 task_service -> scheduler_service; task_service -> conflict_service; task_service -> analytics_service; task_service -> repositories;
 auth_service -> security; auth_service -> repositories; scheduler_service -> priority_service; scheduler_service -> AvailabilityProfile;
 conflict_service -> AvailabilityProfile; workload_service -> AvailabilityProfile; priority_service -> TaskItem [style=dashed];
 scheduler_service -> TaskItem [style=dashed]; Sub -> ServiceError [arrowhead=empty];
}}""")

dot("er", f"""digraph G {{ {STYLE} rankdir=LR; node [shape=record, style=filled, fillcolor="#F7FAFF", color="#1F3A5F"];
 users [label="{{users|PK id\\lUQ username\\lUQ email\\lfull_name\\lpassword_hash (bcrypt)\\lrole: student / admin\\lis_active\\lsession_hours\\lmax_course_hours_per_day\\lcreated_at\\l}}"];
 courses [label="{{courses|PK id\\lFK user_id\\lname\\lcode  (UQ with user_id)\\l}}"];
 tasks [label="{{tasks|PK id\\lFK user_id\\lFK course_id\\ltitle\\ldue_date\\limportance 1..5\\leffort_hours \\> 0\\lhours_done \\>= 0\\lstatus: Todo / In Progress / Done\\lcreated_at\\l}}"];
 deps [label="{{task_dependencies|PK,FK task_id\\lPK,FK prerequisite_id\\lCHECK task_id \\<\\> prerequisite_id\\l}}"];
 wk [label="{{weekday_availability|PK,FK user_id\\lPK weekday 0..6\\lhours 0..24\\l}}"];
 dt [label="{{date_availability|PK,FK user_id\\lPK day\\lhours 0..24\\l}}"];
 users -> courses [label="1 : N", arrowhead=crow]; users -> tasks [label="1 : N", arrowhead=crow]; courses -> tasks [label="1 : N", arrowhead=crow];
 tasks -> deps [label="1 : N (dependent)", arrowhead=crow]; tasks -> deps [label="1 : N (prerequisite)", arrowhead=crow, style=dashed];
 users -> wk [label="1 : 7", arrowhead=crow]; users -> dt [label="1 : N", arrowhead=crow];
}}""")

dot("scheduler_flow", f"""digraph G {{ {STYLE} rankdir=TB; node [shape=box, style="rounded,filled", fillcolor="#EAF1FB", color="#1F3A5F"];
 a [label="Load unfinished tasks with remaining effort > 0"]; b [label="Mark overdue tasks as unschedulable"];
 c [label="For each day from today to latest deadline"]; d [label="capacity left > 0 ?", shape=diamond, fillcolor="#FFF3D6"];
 e [label="Eligible tasks: due >= day, prerequisites finished,\\ncourse daily limit not reached"]; f [label="Any eligible?", shape=diamond, fillcolor="#FFF3D6"];
 g [label="Pick highest SAPI\\n(tie: earliest due, lowest id)"]; h [label="chunk = min(session length, remaining,\\ncapacity left, course limit left)\\nrecord allocation; update remaining & capacity"];
 i [label="Next day"]; j [label="Report leftover tasks as unschedulable\\n(overdue / blocked by prerequisite / short by X h)"]; k [label="Return allocations, unschedulable, daily utilisation"];
 a -> b -> c -> d; d -> e [label="yes"]; d -> i [label="no"]; e -> f; f -> g [label="yes"]; f -> i [label="no"]; g -> h -> d; i -> c [label="more days"]; i -> j [label="done"]; j -> k;
}}""")


def sequence(name, title, actors, messages):
    n = len(actors)
    fig, ax = plt.subplots(figsize=(2.3 * n + 1, 0.62 * len(messages) + 2.2))
    ax.set_xlim(-0.6, n - 0.4); ax.set_ylim(-len(messages) - 0.6, 1.2); ax.axis("off")
    ax.set_title(title, fontsize=12, fontweight="bold", loc="left")
    for i, a in enumerate(actors):
        ax.text(i, 0.8, a, ha="center", va="center", fontsize=9, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.35", fc="#EAF1FB", ec="#1F3A5F"))
        ax.plot([i, i], [0.5, -len(messages) - 0.3], ls="--", color="#8899AA", lw=0.8, zorder=0)
    for k, (s, t, label, *rest) in enumerate(messages):
        y = -k - 0.3
        si, ti = actors.index(s), actors.index(t)
        ret = bool(rest and rest[0] == "ret")
        if si == ti:
            ax.annotate("", xy=(si + 0.02, y - 0.35), xytext=(si + 0.02, y), arrowprops=dict(arrowstyle="-|>", connectionstyle="arc3,rad=-1.6", color="#1F3A5F"))
            ax.text(si + 0.12, y - 0.17, label, fontsize=8, va="center")
            continue
        ax.annotate("", xy=(ti, y), xytext=(si, y), arrowprops=dict(arrowstyle="-|>", color="#B03030" if ret else "#1F3A5F", ls="--" if ret else "-"))
        ax.text((si + ti) / 2, y + 0.1, label, ha="center", va="bottom", fontsize=8)
    fig.tight_layout(); fig.savefig(OUT / f"{name}.png", dpi=130); plt.close(fig)


A = ["Student (UI)", "api_client", "FastAPI route", "auth_service", "repositories", "security (JWT)"]
sequence("seq_auth", "Sequence: login and authenticated request", A, [
    ("Student (UI)", "api_client", "submit credentials"), ("api_client", "FastAPI route", "POST /auth/login"),
    ("FastAPI route", "auth_service", "login(username, password)"), ("auth_service", "repositories", "get_by_username()"),
    ("repositories", "auth_service", "user row", "ret"), ("auth_service", "security (JWT)", "verify_password (bcrypt)"),
    ("auth_service", "security (JWT)", "create_access_token(sub, role, iat, exp)"), ("auth_service", "FastAPI route", "access_token", "ret"),
    ("FastAPI route", "api_client", "200 + JWT", "ret"), ("api_client", "api_client", "keep token in session_state"),
    ("api_client", "FastAPI route", "GET /tasks  (Authorization: Bearer ...)"), ("FastAPI route", "auth_service", "authenticate_token(token)"),
    ("auth_service", "security (JWT)", "decode: signature + expiry + claims"), ("auth_service", "repositories", "load user, check is_active"),
    ("FastAPI route", "api_client", "200 data  /  401 if missing, malformed, expired, invalid", "ret")])
B = ["Student (UI)", "FastAPI route", "task_service", "priority_service", "repositories"]
sequence("seq_task", "Sequence: create a task and calculate its priority", B, [
    ("Student (UI)", "FastAPI route", "POST /tasks (JWT)"), ("FastAPI route", "FastAPI route", "validate token + role"),
    ("FastAPI route", "task_service", "create_task(user_id, ...)"), ("task_service", "repositories", "course.get(user_id, course_id)  [ownership]"),
    ("repositories", "task_service", "course or 404", "ret"), ("task_service", "task_service", "validate fields"),
    ("task_service", "repositories", "task.create(user_id, ...)"), ("FastAPI route", "task_service", "ranked_tasks(user_id)"),
    ("task_service", "priority_service", "rank_tasks / calculate_sapi"), ("priority_service", "task_service", "score + label", "ret"),
    ("FastAPI route", "Student (UI)", "201 task with priority", "ret")])
C = ["Student (UI)", "FastAPI route", "task_service", "scheduler_service", "repositories"]
sequence("seq_schedule", "Sequence: generate a study schedule", C, [
    ("Student (UI)", "FastAPI route", "POST /schedule (JWT)"), ("FastAPI route", "task_service", "schedule(user_id)"),
    ("task_service", "repositories", "load tasks, edges, availability (user_id)"), ("repositories", "task_service", "domain data", "ret"),
    ("task_service", "scheduler_service", "generate_schedule(tasks, edges, profile, prefs)"),
    ("scheduler_service", "scheduler_service", "fill days by SAPI, respect capacity/deps/deadlines"),
    ("scheduler_service", "task_service", "allocations + unschedulable + daily", "ret"), ("FastAPI route", "Student (UI)", "200 schedule", "ret")])
D = ["Student B (UI)", "FastAPI route", "auth_service", "task_service", "repositories"]
sequence("seq_authz", "Sequence: ownership check (User B requests User A's task)", D, [
    ("Student B (UI)", "FastAPI route", "GET /tasks/42 (B's JWT)"), ("FastAPI route", "auth_service", "authenticate_token -> user B"),
    ("FastAPI route", "task_service", "get_task(user_id=B, 42)"), ("task_service", "repositories", "SELECT ... WHERE id=42 AND user_id=B"),
    ("repositories", "task_service", "no row", "ret"), ("task_service", "FastAPI route", "NotFound"), ("FastAPI route", "Student B (UI)", "404 (existence not revealed)", "ret")])
print("diagrams written to", OUT)
