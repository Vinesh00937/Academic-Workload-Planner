"""Progress analytics derived from live data."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ui.components import api_client as api
from ui.components import theme

theme.page_header("Progress", "How far along you are, calculated from your current tasks.")
s = None
with api.guard():
    s = api.get("/analytics")
if s is None:
    st.stop()
if s["total_tasks"] == 0:
    theme.empty_state("Nothing to measure yet", "Progress appears as soon as you add tasks.")
    st.stop()

k = st.columns(5)
k[0].markdown(theme.kpi("Completed", s["completed_tasks"], "#2E9E6B"), unsafe_allow_html=True)
k[1].markdown(theme.kpi("Pending", s["pending_tasks"], "#2F6FDE"), unsafe_allow_html=True)
k[2].markdown(theme.kpi("In progress", s["in_progress_tasks"], "#6B7A90"), unsafe_allow_html=True)
k[3].markdown(theme.kpi("Overdue", s["overdue_tasks"], "#D64545" if s["overdue_tasks"] else "#2E9E6B"), unsafe_allow_html=True)
k[4].markdown(theme.kpi("Remaining work", f"{s['remaining_workload_hours']:.1f} h", "#E0A100"), unsafe_allow_html=True)
st.write("")
c1, c2 = st.columns(2)
with c1:
    st.markdown(f"**Tasks completed: {s['completion_pct']:.1f}%**")
    st.progress(s["completion_pct"] / 100)
with c2:
    st.markdown(f"**Effort completed: {s['effort_completion_pct']:.1f}%**")
    st.progress(min(s["effort_completion_pct"], 100) / 100)

df = pd.DataFrame(s["by_course"])
fig = go.Figure()
fig.add_bar(y=df["course"], x=df["completed"], name="Completed", orientation="h", marker_color=theme.CHART_COLORS["Done"])
fig.add_bar(y=df["course"], x=df["total"] - df["completed"], name="Pending", orientation="h", marker_color=theme.CHART_COLORS["Todo"])
fig.update_layout(barmode="stack", title="Tasks per course", yaxis=dict(autorange="reversed"))
st.plotly_chart(theme.plotly_layout(fig, 70 + 36 * len(df)), width="stretch")

st.subheader("By course")
view = df[["course", "total", "completed", "overdue", "remaining_hours", "completion_pct"]].rename(columns={
    "course": "Course", "total": "Tasks", "completed": "Done", "overdue": "Overdue",
    "remaining_hours": "Hours left", "completion_pct": "Completion"})
st.dataframe(view, hide_index=True, width="stretch",
             column_config={"Completion": st.column_config.ProgressColumn("Completion", min_value=0, max_value=100, format="%.0f%%")})
