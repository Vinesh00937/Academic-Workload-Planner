"""Study schedule: generate, review and export."""
from datetime import date
from html import escape

import pandas as pd
import streamlit as st

from ui.components import api_client as api
from ui.components import theme

theme.page_header("Study schedule", "A day-by-day plan that respects your hours, deadlines and prerequisites.")

if st.button("Generate schedule", type="primary", icon=":material/auto_schedule:"):
    with st.spinner("Building your schedule..."):
        with api.guard():
            st.session_state["schedule"] = api.post("/schedule")
            st.toast("Schedule generated", icon=":material/check_circle:")

res = st.session_state.get("schedule")
if not res:
    theme.empty_state("No schedule yet", "Press Generate schedule to turn your tasks and availability into a plan.")
    st.stop()

days = [d for d in res["daily"] if d["planned_hours"] > 0]
k = st.columns(3)
k[0].markdown(theme.kpi("Hours planned", f"{res['total_planned_hours']:.1f} h", "#14877A"), unsafe_allow_html=True)
k[1].markdown(theme.kpi("Study days", len(days), "#2F6FDE"), unsafe_allow_html=True)
k[2].markdown(theme.kpi("Could not be scheduled", len(res["unschedulable"]), "#D64545" if res["unschedulable"] else "#2E9E6B"),
              unsafe_allow_html=True)
st.write("")

if res["unschedulable"]:
    st.subheader("Could not be scheduled")
    for u in res["unschedulable"]:
        st.markdown(f"<div class='card warn-high'><div class='c-t'>{escape(u['title'])} <span class='sub'>({escape(u['course'])}, due {u['due_date']})</span></div>"
                    f"<div>{escape(u['reason'])}</div><div class='c-s'>{u['unscheduled_hours']:g} h left unplaced</div></div>", unsafe_allow_html=True)

st.subheader("Agenda")
by_day: dict[str, list] = {}
for a in res["allocations"]:
    by_day.setdefault(a["date"], []).append(a)
if not by_day:
    theme.empty_state("Nothing to schedule", "You have no unfinished tasks, or no study hours were configured.")
daily = {d["date"]: d for d in res["daily"]}
for day, items in by_day.items():
    d = daily[day]
    pct = min(100, d["utilization_pct"] or 0)
    sess = "".join(f"<div class='sess'><span>{escape(i['title'])} <span class='sub'>{escape(i['course'])}</span></span><b>{i['hours']:g} h</b></div>" for i in items)
    st.markdown(f"<div class='day'><div class='day-h'><span>{date.fromisoformat(day).strftime('%A, %d %B')}</span>"
                f"<span>{d['planned_hours']:g} / {d['capacity_hours']:g} h</span></div><div class='bar'><i style='width:{pct}%'></i></div>{sess}</div>",
                unsafe_allow_html=True)

if res["allocations"]:
    df = pd.DataFrame(res["allocations"])[["date", "course", "title", "hours"]]
    df.columns = ["Date", "Course", "Task", "Hours"]
    st.download_button("Download schedule (CSV)", df.to_csv(index=False).encode("utf-8"), "my_schedule.csv", "text/csv",
                       icon=":material/download:")
with st.expander("How is this schedule built?"):
    st.markdown(
        "1. Only unfinished tasks with hours left are planned.\n"
        "2. Days are filled from today onward, never beyond the hours you set for that day.\n"
        "3. For each free slot the highest-priority task whose prerequisites are finished is chosen (ties: earliest deadline).\n"
        "4. Work is split into sessions no longer than your preferred session length.\n"
        "5. Nothing is planned after a task's due date. Anything that does not fit is listed above instead of being dropped.")
