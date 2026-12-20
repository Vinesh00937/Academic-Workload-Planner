"""Administrator dashboard: accounts and aggregate statistics only (no private task data)."""
import pandas as pd
import streamlit as st

from ui.components import api_client as api
from ui.components import theme

theme.page_header("Administration", "Manage accounts. Student tasks and courses are private and not shown here.")
stats = users = None
with api.guard():
    stats = api.get("/admin/stats")
    users = api.get("/admin/users")
if stats is None:
    st.stop()

k = st.columns(4)
k[0].markdown(theme.kpi("Students", stats["users"], "#2F6FDE", f"{stats['active_users']} active"), unsafe_allow_html=True)
k[1].markdown(theme.kpi("Courses", stats["courses"], "#14877A"), unsafe_allow_html=True)
k[2].markdown(theme.kpi("Tasks", stats["tasks"], "#E0A100"), unsafe_allow_html=True)
k[3].markdown(theme.kpi("Tasks completed", stats["completed_tasks"], "#2E9E6B"), unsafe_allow_html=True)
st.write("")
df = pd.DataFrame(users)
df["is_active"] = df["is_active"].map({1: "Active", 0: "Deactivated"})
st.dataframe(df.rename(columns={"id": "ID", "username": "Username", "email": "Email", "full_name": "Name", "role": "Role",
                                "is_active": "Status", "created_at": "Created"}), hide_index=True, width="stretch")

st.subheader("Change account status")
me = st.session_state["user"]["id"]
choices = {u["id"]: u for u in users if u["id"] != me}
if choices:
    uid = st.selectbox("Account", list(choices), format_func=lambda i: f"{choices[i]['username']} ({choices[i]['role']})")
    c1, c2, _ = st.columns([1, 1, 4])
    if c1.button("Deactivate", disabled=not choices[uid]["is_active"]):
        with api.guard():
            api.post(f"/admin/users/{uid}/deactivate")
            st.rerun()
    if c2.button("Activate", disabled=bool(choices[uid]["is_active"])):
        with api.guard():
            api.post(f"/admin/users/{uid}/activate")
            st.rerun()
