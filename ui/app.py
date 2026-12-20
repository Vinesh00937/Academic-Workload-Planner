"""Streamlit entry point: `streamlit run ui/app.py` (the API must be running)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from ui.components import api_client as api
from ui.components import theme

st.set_page_config(page_title="Academic Workload Planner", page_icon=":material/event_note:", layout="wide")

if api.token_expired(st.session_state.get("token")):                  # FR-11: expiry => re-authenticate
    api.logout("Your session has expired. Please sign in again.")

theme.inject(st.session_state.get("dark", False))

if not st.session_state.get("token"):
    navigation = st.navigation([st.Page("views/auth.py", title="Sign in", icon=":material/login:")], position="hidden")
    navigation.run()
    st.stop()

if "user" not in st.session_state:
    with api.guard():
        st.session_state["user"] = api.get("/auth/me")
    if "user" not in st.session_state:
        st.stop()
user = st.session_state["user"]

if user["role"] == "admin":
    pages = [st.Page("views/admin.py", title="Administration", icon=":material/admin_panel_settings:", default=True)]
else:
    pages = [
        st.Page("views/dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
        st.Page("views/tasks.py", title="Tasks", icon=":material/checklist:"),
        st.Page("views/courses.py", title="Courses", icon=":material/menu_book:"),
        st.Page("views/planner.py", title="Planner", icon=":material/calendar_month:"),
        st.Page("views/schedule.py", title="Schedule", icon=":material/event_available:"),
        st.Page("views/analytics.py", title="Progress", icon=":material/monitoring:"),
        st.Page("views/settings.py", title="Availability", icon=":material/tune:"),
    ]
navigation = st.navigation(pages)

with st.sidebar:
    name = user.get("full_name") or user["username"]
    initials = "".join(p[0] for p in name.split()[:2]).upper() or "?"
    from html import escape
    st.markdown(f"<div class='who'><div class='avatar'>{escape(initials)}</div><div><div class='who-n'>{escape(name)}</div>"
                f"<div class='who-r'>{escape(user['role'].title())}</div></div></div>", unsafe_allow_html=True)
    st.toggle("Dark mode", key="dark")
    if st.button("Log out", width="stretch", icon=":material/logout:"):
        api.logout("You have been signed out.")
        st.rerun()

navigation.run()
