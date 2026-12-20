"""Availability: weekly study hours, date overrides and scheduling preferences."""
from datetime import date, timedelta

import streamlit as st

from ui.components import api_client as api
from ui.components import theme

theme.page_header("Availability", "Tell the planner how many hours you can study.")
data = None
with api.guard():
    data = api.get("/availability")
if data is None:
    st.stop()
if sum(d["hours"] for d in data["weekday"]) == 0:
    st.info("You have no study hours set yet, so nothing can be scheduled. Set your usual weekly hours below.")

st.subheader("Usual weekly hours")
names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
with st.form("weekly"):
    cols = st.columns(7)
    vals = [cols[i].number_input(names[i], 0.0, 24.0, float(data["weekday"][i]["hours"]), 0.5, key=f"wk{i}") for i in range(7)]
    if st.form_submit_button("Save weekly hours", type="primary"):
        with api.guard():
            for i, v in enumerate(vals):
                api.put(f"/availability/weekday/{i}", json={"hours": v})
            st.toast("Weekly hours saved", icon=":material/check_circle:")
            st.rerun()

st.subheader("Special days")
st.caption("Override one date, for example an exam day or a trip.")
with st.form("override", clear_on_submit=True):
    c1, c2 = st.columns(2)
    day = c1.date_input("Date", date.today() + timedelta(days=1))
    hours = c2.number_input("Study hours that day", 0.0, 24.0, 0.0, 0.5)
    if st.form_submit_button("Save override"):
        with api.guard():
            api.put(f"/availability/date/{day.isoformat()}", json={"hours": hours})
            st.rerun()
for item in data["dates"]:
    r1, r2 = st.columns([5, 1])
    r1.markdown(f"**{date.fromisoformat(item['day']).strftime('%a %d %b %Y')}**: {item['hours']:g} h")
    if r2.button("Remove", key=f"rm_{item['day']}"):
        with api.guard():
            api.delete(f"/availability/date/{item['day']}")
            st.rerun()

st.subheader("Scheduling preferences")
with st.form("prefs"):
    c1, c2 = st.columns(2)
    session = c1.number_input("Preferred session length (hours)", 0.25, 8.0, float(data["session_hours"]), 0.25)
    limit_on = c2.checkbox("Limit hours per course per day", value=data["max_course_hours_per_day"] is not None)
    limit = c2.number_input("Max hours per course per day", 0.25, 24.0, float(data["max_course_hours_per_day"] or 3.0), 0.25)
    if st.form_submit_button("Save preferences", type="primary"):
        with api.guard():
            api.put("/preferences", json={"session_hours": session, "max_course_hours_per_day": limit if limit_on else None})
            st.toast("Preferences saved", icon=":material/check_circle:")
            st.rerun()
