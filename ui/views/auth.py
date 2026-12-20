"""Authentication page: sign in / create account."""
import re

import streamlit as st

from ui.components import api_client as api

flash = st.session_state.pop("flash", None)
_, mid, _ = st.columns([1, 1.5, 1])
with mid:
    st.markdown("<div style='height:6vh'></div><p class='auth-title'>Academic Workload Planner</p>"
                "<p class='auth-sub'>Plan, prioritise and schedule your coursework in one place.</p>",
                unsafe_allow_html=True)
    if flash:
        st.info(flash)
    tab_in, tab_up = st.tabs(["Sign in", "Create account"])

    with tab_in:
        with st.form("login_form"):
            username = st.text_input("Username", autocomplete="username")
            password = st.text_input("Password", type="password", autocomplete="current-password")
            submitted = st.form_submit_button("Sign in", type="primary", width="stretch")
        if submitted:
            if not username or not password:
                st.error("Enter your username and password.")
            else:
                try:
                    res = api.post("/auth/login", json={"username": username, "password": password})
                    st.session_state["token"] = res["access_token"]
                    st.session_state.pop("user", None)
                    st.rerun()
                except api.ApiError as exc:
                    st.error(exc.detail)
        st.caption("Demo accounts: student1 / Student1234, student2 / Student5678 (run the seed script first).")

    with tab_up:
        full_name = st.text_input("Full name", key="reg_name")
        new_user = st.text_input("Username", key="reg_user", help="3-30 characters: letters, digits, _ or .")
        email = st.text_input("Email", key="reg_email")
        pw = st.text_input("Password", type="password", key="reg_pw")
        checks = [("8+ characters", len(pw) >= 8), ("a letter", bool(re.search(r"[A-Za-z]", pw))),
                  ("a digit", bool(re.search(r"\d", pw)))]
        if pw:
            st.markdown("<div class='pw-hint'>" + " &nbsp; ".join(("✓ " if ok else "✗ ") + t for t, ok in checks) + "</div>",
                        unsafe_allow_html=True)
        pw2 = st.text_input("Confirm password", type="password", key="reg_pw2")
        if st.button("Create account", type="primary", width="stretch"):
            if pw != pw2:
                st.error("The two passwords do not match.")
            else:
                try:
                    api.post("/auth/register", json={"username": new_user, "email": email, "password": pw,
                                                     "full_name": full_name})
                    st.success("Account created. Switch to the Sign in tab to continue.")
                except api.ApiError as exc:
                    st.error(exc.detail)
