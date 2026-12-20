"""Student dashboard: KPIs, top priorities, workload and progress charts."""
from collections import Counter
from datetime import date, timedelta

import plotly.graph_objects as go
import streamlit as st

from ui.components import api_client as api
from ui.components import theme

today = date.today()
user = st.session_state["user"]
first = (user.get("full_name") or user["username"]).split()[0]
theme.page_header(f"Hello, {first}", today.strftime("%A, %d %B %Y"))

stats = tasks = wl = conflicts = None
with api.guard():
    stats = api.get("/analytics")
    tasks = api.get("/tasks")
    wl = api.get("/workload", params={"start": today.isoformat(), "end": (today + timedelta(days=13)).isoformat()})
    conflicts = api.get("/conflicts")
if stats is None:
    st.stop()

if stats["total_tasks"] == 0:
    theme.empty_state("No tasks yet", "Add a course, then add your first task to see priorities and workload here.")
    c1, c2 = st.columns(2)
    c1.page_link("views/courses.py", label="Add a course", icon=":material/menu_book:")
    c2.page_link("views/tasks.py", label="Add a task", icon=":material/add_task:")
    st.stop()

k = st.columns(4)
k[0].markdown(theme.kpi("Completion", f"{stats['completion_pct']:.0f}%", "#14877A",
                        f"{stats['completed_tasks']} of {stats['total_tasks']} tasks done"), unsafe_allow_html=True)
k[1].markdown(theme.kpi("Pending tasks", stats["pending_tasks"], "#2F6FDE",
                        f"{stats['due_next_7_days']} due in the next 7 days"), unsafe_allow_html=True)
k[2].markdown(theme.kpi("Overdue", stats["overdue_tasks"], "#D64545" if stats["overdue_tasks"] else "#2E9E6B",
                        "needs attention" if stats["overdue_tasks"] else "all on time"), unsafe_allow_html=True)
k[3].markdown(theme.kpi("Remaining work", f"{stats['remaining_workload_hours']:.1f} h", "#E0A100",
                        "estimated hours left"), unsafe_allow_html=True)
st.write("")

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("Work on these first")
    top = [t for t in tasks if t["status"] != "Done"][:5]
    for t in top:
        st.markdown(
            f"<div class='prio-row'>{theme.priority_badge(t['priority_label'], t['priority_score'])}"
            f"<div><div class='t'>{theme.escape(t['title'])}</div>"
            f"<div class='m'>{theme.escape(t['course'])} · {theme.fmt_due(t['due_date'], today)} · {t['remaining_hours']:g} h left</div></div>"
            f"<div class='sp'></div>{theme.status_badge(t['status'])}</div>", unsafe_allow_html=True)
    if not top:
        st.success("Everything is complete. Nice work.")
with right:
    st.subheader("Heads-up")
    high = [c for c in conflicts if c["severity"] == "high"]
    if not conflicts:
        st.success("No planning conflicts detected.")
    else:
        st.markdown(f"**{len(conflicts)}** planning issue(s), **{len(high)}** serious.")
        for c in conflicts[:3]:
            st.markdown(f"<div class='card warn-{c['severity']}'><div class='c-t'>{theme.escape(c['type'].replace('_', ' ').capitalize())}</div>"
                        f"<div class='c-s'>{theme.escape(c['message'])}</div></div>", unsafe_allow_html=True)
        st.page_link("views/planner.py", label="See all conflicts", icon=":material/calendar_month:")

c1, c2 = st.columns(2, gap="large")
with c1:
    days = wl["days"]
    fig = go.Figure()
    fig.add_bar(x=[d["date"] for d in days], y=[d["workload_hours"] for d in days], name="Workload needed",
                marker_color=[theme.CHART_COLORS["over"] if d["overloaded"] else theme.CHART_COLORS["Done"] for d in days])
    fig.add_scatter(x=[d["date"] for d in days], y=[d["capacity_hours"] for d in days], name="Hours available",
                    mode="lines+markers", line=dict(color=theme.CHART_COLORS["cap"], width=2, shape="hv"))
    fig.update_layout(title="Next 14 days: workload vs availability", yaxis_title="Hours")
    st.plotly_chart(theme.plotly_layout(fig), width="stretch")
with c2:
    counts = Counter(t["status"] for t in tasks)
    fig = go.Figure(go.Pie(labels=list(counts), values=list(counts.values()), hole=0.62, sort=False,
                           marker_colors=[theme.CHART_COLORS[s] for s in counts]))
    fig.update_layout(title="Tasks by status")
    st.plotly_chart(theme.plotly_layout(fig), width="stretch")

courses = stats["by_course"]
fig = go.Figure(go.Bar(y=[c["course"] for c in courses], x=[c["completion_pct"] for c in courses], orientation="h",
                       marker_color=theme.CHART_COLORS["Done"], text=[f"{c['completion_pct']:.0f}%" for c in courses]))
fig.update_layout(title="Progress by course", xaxis=dict(range=[0, 100], title="% of tasks completed"),
                  yaxis=dict(autorange="reversed"))
st.plotly_chart(theme.plotly_layout(fig, 60 + 38 * len(courses)), width="stretch")
