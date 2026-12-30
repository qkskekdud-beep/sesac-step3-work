import api_client
import streamlit as st

st.title("버추얼 아이돌 팬 라운지")
notice = st.session_state.pop("login_notice", None)
if notice:
    st.info(notice)

login_tab, register_tab = st.tabs(["로그인", "팬 가입"])
with login_tab, st.form("login_form"):
    username = st.text_input("아이디", key="login_username")
    password = st.text_input("비밀번호", type="password", key="login_password")
    if st.form_submit_button("로그인", type="primary"):
        try:
            result = api_client.request(
                "POST", "/auth/login", body={"username": username, "password": password}
            )
        except api_client.APIError as error:
            st.error(str(error))
        else:
            st.session_state.clear()
            st.session_state["token"] = result["access_token"]
            st.rerun()

with register_tab, st.form("register_form", clear_on_submit=True):
    new_username = st.text_input("아이디", key="register_username")
    nickname = st.text_input("닉네임", key="register_nickname")
    new_password = st.text_input("비밀번호", type="password", key="register_password")
    if st.form_submit_button("팬 가입", type="primary"):
        try:
            api_client.request(
                "POST",
                "/auth/register",
                body={
                    "username": new_username,
                    "nickname": nickname,
                    "password": new_password,
                },
            )
        except api_client.APIError as error:
            st.error(str(error))
        else:
            st.success("가입했어요. 로그인 탭에서 로그인해 주세요.")
