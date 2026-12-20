"""Courses: create, rename and delete."""
from html import escape

import streamlit as st

from ui.components import api_client as api
from ui.components import theme

theme.page_header("Courses", "The subjects your tasks belong to.")

courses = tasks = None
with api.guard():
    courses = api.get("/courses")
    tasks = api.get("/tasks")
if courses is None:
    st.stop()

with st.expander("Add a course", expanded=not courses):
    with st.form("add_course", clear_on_submit=True):
        c1, c2 = st.columns([3, 1])
        name = c1.text_input("Course name", max_chars=100)
        code = c2.text_input("Code", max_chars=20, placeholder="CSC3109")
        if st.form_submit_button("Add course", type="primary"):
            with api.guard():
                api.post("/courses", json={"name": name, "code": code})
                st.toast("Course added", icon=":material/check_circle:")
                st.rerun()

if not courses:
    theme.empty_state("No courses yet", "Add your first course above, then start adding tasks.")
    st.stop()

count = {c["id"]: [0, 0] for c in courses}
for t in tasks:
    count[t["course_id"]][0] += 1
    count[t["course_id"]][1] += t["status"] != "Done"
rows = "".join(f"<tr><td><b>{escape(c['code'])}</b></td><td>{escape(c['name'])}</td><td>{count[c['id']][0]}</td>"
               f"<td>{count[c['id']][1]}</td></tr>" for c in courses)
st.markdown("<div class='tw'><table class='tt'><thead><tr><th>Code</th><th>Course</th><th>Tasks</th><th>Pending</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div>", unsafe_allow_html=True)

st.subheader("Edit or delete")
by_id = {c["id"]: c for c in courses}
sel = st.selectbox("Course", list(by_id), format_func=lambda i: f"{by_id[i]['code']} - {by_id[i]['name']}", label_visibility="collapsed")
with st.form(f"edit_course_{sel}"):
    c1, c2 = st.columns([3, 1])
    new_name = c1.text_input("Course name", by_id[sel]["name"])
    new_code = c2.text_input("Code", by_id[sel]["code"])
    if st.form_submit_button("Save course"):
        with api.guard():
            api.put(f"/courses/{sel}", json={"name": new_name, "code": new_code})
            st.toast("Course updated", icon=":material/check_circle:")
            st.rerun()
with st.expander("Delete this course"):
    st.warning(f"This also deletes its {count[sel][0]} task(s).")
    ok = st.checkbox("I understand this cannot be undone", key=f"dc_{sel}")
    if st.button("Delete course", disabled=not ok):
        with api.guard():
            api.delete(f"/courses/{sel}")
            st.rerun()
