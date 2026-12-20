"""Planner: workload analysis, conflict detection and dependency map."""
from datetime import date, timedelta
from html import escape

import plotly.graph_objects as go
import streamlit as st

from ui.components import api_client as api
from ui.components import theme

today = date.today()
theme.page_header("Planner", "Check whether your workload fits the hours you have.")
tab_w, tab_c, tab_d = st.tabs(["Workload", "Conflicts", "Dependencies"])

with tab_w:
    mode = st.radio("Period", ["Day", "Week", "Custom"], horizontal=True, index=1)
    if mode == "Day":
        start = end = st.date_input("Day", today)
    elif mode == "Week":
        pick = st.date_input("Any day in the week", today)
        start = pick - timedelta(days=pick.weekday())
        end = start + timedelta(days=6)
        st.caption(f"Week of {start.strftime('%d %b')} to {end.strftime('%d %b %Y')}")
    else:
        r = st.date_input("Date range", (today, today + timedelta(days=13)))
        start, end = (r[0], r[1]) if isinstance(r, tuple) and len(r) == 2 else (today, today + timedelta(days=13))
    wl = None
    with api.guard():
        wl = api.get("/workload", params={"start": start.isoformat(), "end": end.isoformat()})
    if wl:
        k = st.columns(4)
        k[0].markdown(theme.kpi("Estimated work", f"{wl['total_workload_hours']:.1f} h", "#2F6FDE", "spread evenly until each due date"), unsafe_allow_html=True)
        k[1].markdown(theme.kpi("Hours available", f"{wl['capacity_hours']:.1f} h", "#14877A"), unsafe_allow_html=True)
        util = "n/a" if wl["utilization_pct"] is None else f"{wl['utilization_pct']:.0f}%"
        k[2].markdown(theme.kpi("Utilisation", util, "#D64545" if wl["overloaded"] else "#2E9E6B",
                                "overloaded" if wl["overloaded"] else "within capacity"), unsafe_allow_html=True)
        k[3].markdown(theme.kpi("Due in period", f"{wl['due_in_period_hours']:.1f} h", "#E0A100", "work with a deadline here"), unsafe_allow_html=True)
        if wl["overloaded_days"]:
            st.error("Over capacity on: " + ", ".join(date.fromisoformat(d).strftime("%a %d %b") for d in wl["overloaded_days"]))
        else:
            st.success("Your planned workload fits your available hours for this period.")
        days = wl["days"]
        fig = go.Figure()
        fig.add_bar(x=[d["date"] for d in days], y=[d["workload_hours"] for d in days], name="Workload",
                    marker_color=[theme.CHART_COLORS["over"] if d["overloaded"] else theme.CHART_COLORS["Done"] for d in days])
        fig.add_scatter(x=[d["date"] for d in days], y=[d["capacity_hours"] for d in days], name="Available",
                        mode="lines+markers", line=dict(color=theme.CHART_COLORS["cap"], shape="hv"))
        fig.update_layout(yaxis_title="Hours")
        st.plotly_chart(theme.plotly_layout(fig), width="stretch")

    st.subheader("Four-week heatmap")
    monday = today - timedelta(days=today.weekday())
    heat = None
    with api.guard():
        heat = api.get("/workload", params={"start": monday.isoformat(), "end": (monday + timedelta(days=27)).isoformat()})
    if heat:
        z, text = [], []
        for w in range(4):
            row, trow = [], []
            for d in heat["days"][w * 7:(w + 1) * 7]:
                u = d["utilization_pct"] if d["utilization_pct"] is not None else (150 if d["workload_hours"] > 0 else 0)
                row.append(min(u, 150))
                trow.append(f"{d['workload_hours']:.1f} / {d['capacity_hours']:.1f} h")
            z.append(row); text.append(trow)
        fig = go.Figure(go.Heatmap(z=z, text=text, texttemplate="%{text}", x=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
                                   y=[(monday + timedelta(weeks=i)).strftime("Week of %d %b") for i in range(4)],
                                   zmin=0, zmax=150, colorscale=[[0, "#DDF0EA"], [0.55, "#F6D98B"], [0.75, "#F2A65A"], [1, "#D64545"]],
                                   colorbar=dict(title="% used"), xgap=3, ygap=3))
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(theme.plotly_layout(fig, 280), width="stretch")
        st.caption("Each cell shows workload needed / hours available. Red cells are over capacity.")

with tab_c:
    conflicts = None
    with api.guard():
        conflicts = api.get("/conflicts")
    if conflicts is not None:
        if not conflicts:
            st.success("No conflicts found. Your deadlines and capacity look realistic.")
        for c in conflicts:
            title = c["type"].replace("_", " ").capitalize()
            st.markdown(f"<div class='card warn-{c['severity']}'><div class='c-t'>{escape(title)} {theme.badge(c['severity'], '#D64545' if c['severity']=='high' else '#C99700')}</div>"
                        f"<div>{escape(c['message'])}</div><div class='c-s'>Suggestion: {escape(c['suggestion'])}</div></div>",
                        unsafe_allow_html=True)

with tab_d:
    tasks = edges = None
    with api.guard():
        tasks = api.get("/tasks")
        edges = api.get("/dependencies")
    if tasks is not None:
        by_id = {t["id"]: t for t in tasks}
        shown = [e for e in edges if by_id.get(e["task_id"], {}).get("status") != "Done" or by_id.get(e["prerequisite_id"], {}).get("status") != "Done"]
        if not shown:
            theme.empty_state("No open dependencies", "Add prerequisites from the Tasks page to see chains here.")
        else:
            colors = {"Todo": "#E4E9F1", "In Progress": "#CFE0FF", "Done": "#CDEBDD"}
            ids = {e["task_id"] for e in shown} | {e["prerequisite_id"] for e in shown}
            lines = ["digraph G { rankdir=LR; node [shape=box, style=\"rounded,filled\", fontname=Helvetica, fontsize=11];"]
            for i in ids:
                t = by_id[i]
                label = f"{t['title']}\\n{t['course']} - due {t['due_date']}".replace('"', "'")
                lines.append(f'n{i} [label="{label}", fillcolor="{colors[t["status"]]}"];')
            for e in shown:
                lines.append(f"n{e['prerequisite_id']} -> n{e['task_id']};")
            lines.append("}")
            st.graphviz_chart("\n".join(lines), width="stretch")
            st.caption("Arrows point from a prerequisite to the task that depends on it. Blue = in progress, green = done.")
