import api_client
import streamlit as st
from session import log_out, show_protected_error

st.set_page_config(page_title="버추얼 아이돌 팬 라운지", layout="centered")

token = st.session_state.get("token")
if token:
    try:
        member = api_client.request("GET", "/auth/me", token=token)
    except api_client.APIError as error:
        show_protected_error(error)
        st.button("다시 연결")
        if st.button("로그아웃", key="offline_logout"):
            log_out()
            st.rerun()
        st.stop()

    st.session_state["member"] = member
    with st.sidebar:
        st.write(f"{member['nickname']} 님")
        if st.button("로그아웃", key="logout"):
            log_out()
            st.rerun()

    pages = [
        st.Page("fan.py", title="팬 페이지", icon=":material/forum:", default=True)
    ]
    if member["role"] == "manager":
        pages.append(
            st.Page("manager.py", title="매니저", icon=":material/calendar_month:")
        )
else:
    pages = [st.Page("auth.py", title="로그인", default=True)]

st.navigation(pages).run()
