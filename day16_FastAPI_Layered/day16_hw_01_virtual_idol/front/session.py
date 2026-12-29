import api_client
import streamlit as st


def log_out(message: str | None = None) -> None:
    st.session_state.clear()
    if message:
        st.session_state["login_notice"] = message


def show_protected_error(error: api_client.APIError) -> None:
    if error.status == 401:
        log_out("로그인이 만료됐어요. 다시 로그인해 주세요.")
        st.rerun()
    st.error(str(error))
