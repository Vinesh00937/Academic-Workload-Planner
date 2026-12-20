"""Tasks: filter, add, edit, delete, progress and prerequisites."""
from datetime import date, timedelta
from html import escape

import streamlit as st

from ui.components import api_client as api
from ui.components import theme

today = date.today()
theme.page_header("Tasks", "Everything you have to do, ranked by priority.")

tasks = courses = edges = None
with api.guard():
    tasks = api.get("/tasks")
    courses = api.get("/courses")
    edges = api.get("/dependencies")
if tasks is None:
    st.stop()
by_id = {t["id"]: t for t in tasks}
course_name = {c["id"]: f"{c['code']} - {c['name']}" for c in courses}


@st.dialog("Add task")
def add_task_dialog():
    with st.form("add_task"):
        title = st.text_input("Title", max_chars=150)
        course_id = st.selectbox("Course", list(course_name), format_func=course_name.get)
        due = st.date_input("Due date", value=today + timedelta(days=7))
        importance = st.slider("Importance (1 = minor, 5 = critical)", 1, 5, 3)
        effort = st.number_input("Estimated effort (hours)", min_value=0.5, max_value=500.0, value=2.0, step=0.5)
        status = st.selectbox("Status", ["Todo", "In Progress"])
        if st.form_submit_button("Save task", type="primary", width="stretch"):
            with api.guard():
                new = api.post("/tasks", json={"course_id": course_id, "title": title, "due_date": due.isoformat(),
                                               "importance": importance, "effort_hours": effort, "status": status})
                st.session_state["flash_toast"] = f"Task added: priority {new['priority_label']} ({new['priority_score']:.0f})"
                st.rerun()


top_l, top_r = st.columns([4, 1])
with top_r:
    if courses and st.button("Add task", type="primary", width="stretch", icon=":material/add:"):
        add_task_dialog()
if "flash_toast" in st.session_state:
    st.toast(st.session_state.pop("flash_toast"), icon=":material/check_circle:")

if not courses:
    theme.empty_state("Add a course first", "Tasks belong to a course. Create one on the Courses page.")
    st.page_link("views/courses.py", label="Go to Courses", icon=":material/menu_book:")
    st.stop()

with st.expander("How is priority calculated?"):
    st.markdown(
        "Each task gets a **Slack-Adjusted Priority Index (SAPI)** from 0 to 100:\n\n"
        "- **Slack** = days left − (remaining hours ÷ your average daily study hours). Less slack means more urgent.\n"
        "- **Urgency** rises smoothly as slack shrinks and is maximal when the task is overdue.\n"
        "- **Importance** (1-5) scales the score, larger tasks get a gentle early-start boost, and tasks that block other tasks get a bonus.\n\n"
        "Labels: **Critical** ≥ 75, **High** ≥ 50, **Medium** ≥ 25, otherwise **Low**. Completed tasks score 0.")

f1, f2, f3, f4, f5 = st.columns([2.2, 1.6, 1.2, 1.2, 1.4])
q = f1.text_input("Search", placeholder="Search by title", label_visibility="collapsed")
f_course = f2.selectbox("Course", ["All courses"] + list(course_name.values()), label_visibility="collapsed")
f_status = f3.selectbox("Status", ["Any status", "Todo", "In Progress", "Done"], label_visibility="collapsed")
f_label = f4.selectbox("Priority", ["Any priority", "Critical", "High", "Medium", "Low"], label_visibility="collapsed")
f_due = f5.selectbox("Due", ["Any due date", "Overdue", "Next 7 days", "Next 30 days"], label_visibility="collapsed")


def keep(t) -> bool:
    if q and q.lower() not in t["title"].lower():
        return False
    if f_course != "All courses" and course_name[t["course_id"]] != f_course:
        return False
    if f_status != "Any status" and t["status"] != f_status:
        return False
    if f_label != "Any priority" and t["priority_label"] != f_label:
        return False
    d = t["days_left"]
    if f_due == "Overdue" and not t["overdue"]:
        return False
    if f_due == "Next 7 days" and not (0 <= d <= 7 and t["status"] != "Done"):
        return False
    if f_due == "Next 30 days" and not (0 <= d <= 30 and t["status"] != "Done"):
        return False
    return True


shown = [t for t in tasks if keep(t)]
if not tasks:
    theme.empty_state("No tasks yet", "Use Add task to enter your first assignment, quiz or exam.")
elif not shown:
    theme.empty_state("No tasks match these filters", "Clear a filter or the search box to see more.")
else:
    rows = []
    for t in shown:
        cls = "done" if t["status"] == "Done" else "od" if t["overdue"] else ""
        blocked = f"<div class='sub'>Waiting for: {escape(', '.join(t['blocked_by']))}</div>" if t["blocked_by"] else ""
        rows.append(
            f"<tr class='{cls}'><td>{theme.priority_badge(t['priority_label'], t['priority_score']) if t['status'] != 'Done' else theme.badge('Done', '#6B7A90')}</td>"
            f"<td><b>{escape(t['title'])}</b>{blocked}</td><td>{escape(t['course'])}</td>"
            f"<td>{escape(theme.fmt_due(t['due_date'], today))}</td><td>{t['importance']}/5</td>"
            f"<td>{t['remaining_hours']:g} / {t['effort_hours']:g} h</td><td>{theme.status_badge(t['status'])}</td></tr>")
    st.markdown("<div class='tw'><table class='tt'><thead><tr><th>Priority</th><th>Task</th><th>Course</th><th>Due</th>"
                "<th>Importance</th><th>Hours left</th><th>Status</th></tr></thead><tbody>" + "".join(rows)
                + "</tbody></table></div>", unsafe_allow_html=True)
    st.caption(f"Showing {len(shown)} of {len(tasks)} tasks.")

if not tasks:
    st.stop()

st.subheader("Manage a task")
options = [t["id"] for t in tasks]
sel = st.selectbox("Choose a task", options, label_visibility="collapsed",
                   format_func=lambda i: f"{by_id[i]['title']}  ·  {by_id[i]['course']}  ·  due {by_id[i]['due_date']}")
t = by_id[sel]
if t["blocked_by"]:
    st.warning("This task is blocked until you finish: " + ", ".join(t["blocked_by"]))

with st.form(f"edit_{sel}"):
    c1, c2 = st.columns(2)
    title = c1.text_input("Title", t["title"], max_chars=150)
    cid = c2.selectbox("Course", list(course_name), index=list(course_name).index(t["course_id"]), format_func=course_name.get)
    c3, c4, c5 = st.columns(3)
    due = c3.date_input("Due date", date.fromisoformat(t["due_date"]))
    importance = c4.slider("Importance", 1, 5, t["importance"])
    effort = c5.number_input("Estimated effort (h)", 0.5, 500.0, float(t["effort_hours"]), 0.5)
    c6, c7 = st.columns(2)
    status = c6.selectbox("Status", ["Todo", "In Progress", "Done"], index=["Todo", "In Progress", "Done"].index(t["status"]))
    hours_done = c7.number_input("Hours already done", 0.0, 500.0, float(min(t["hours_done"], effort)), 0.5)
    if st.form_submit_button("Save changes", type="primary"):
        with api.guard():
            api.put(f"/tasks/{sel}", json={"title": title, "course_id": cid, "due_date": due.isoformat(),
                                           "importance": importance, "effort_hours": effort, "status": status,
                                           "hours_done": hours_done})
            st.session_state["flash_toast"] = "Changes saved"
            st.rerun()

a1, a2 = st.columns([1, 3])
with a1:
    if t["status"] != "Done" and st.button("Mark as done", icon=":material/check:", width="stretch"):
        with api.guard():
            api.put(f"/tasks/{sel}", json={"status": "Done"})
            st.session_state["flash_toast"] = "Task completed"
            st.rerun()

st.markdown("**Prerequisites** (tasks that must be finished first)")
current = [p for (tid, p) in [(e["task_id"], e["prerequisite_id"]) for e in edges] if tid == sel]
for p in current:
    r1, r2 = st.columns([5, 1])
    r1.markdown(f"{theme.status_badge(by_id[p]['status'])} &nbsp; {escape(by_id[p]['title'])}", unsafe_allow_html=True)
    if r2.button("Remove", key=f"rm_{sel}_{p}"):
        with api.guard():
            api.delete(f"/tasks/{sel}/dependencies/{p}")
            st.rerun()
candidates = [i for i in options if i != sel and i not in current]
if candidates:
    d1, d2 = st.columns([5, 1])
    new_p = d1.selectbox("Add prerequisite", candidates, label_visibility="collapsed", key=f"np_{sel}",
                         format_func=lambda i: f"{by_id[i]['title']}  ·  {by_id[i]['course']}")
    if d2.button("Add", key=f"add_dep_{sel}"):
        with api.guard():
            api.post(f"/tasks/{sel}/dependencies", json={"prerequisite_id": new_p})
            st.rerun()

with st.expander("Delete this task"):
    confirm = st.checkbox("I understand this cannot be undone", key=f"del_ok_{sel}")
    if st.button("Delete task", disabled=not confirm, key=f"del_{sel}"):
        with api.guard():
            api.delete(f"/tasks/{sel}")
            st.session_state["flash_toast"] = "Task deleted"
            st.rerun()
