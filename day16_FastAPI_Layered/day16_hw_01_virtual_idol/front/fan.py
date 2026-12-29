from typing import Any

import api_client
import streamlit as st
from session import show_protected_error

FAN_STYLE = """
<style>
.st-key-idol_profile {
    background: linear-gradient(115deg, #EBD9BD 0%, #F7ECDA 58%, #FCF8EF 100%);
    border-radius: 1rem;
}
.st-key-idol_profile img {
    filter: drop-shadow(0 4px 10px rgba(36, 73, 174, 0.14));
}
.st-key-chat_history [data-testid="stText"] {
    font-family: inherit;
    white-space: pre-wrap;
}
</style>
"""


def show_turn(turn: dict[str, Any], idol_name: str) -> None:
    with st.chat_message("user"):
        st.text(turn["message"])
    with st.chat_message(idol_name, avatar=":material/auto_awesome:"):
        st.text(turn["reply"])
        if turn["image_url"]:
            st.image(
                api_client.image_url(turn["image_url"]),
                caption=f"{idol_name}의 사진",
                width=320,
            )


def show_chat(token: str, profile: dict[str, Any]) -> None:
    idol_name = profile["name"]
    path = f"/chats/{profile['idol_number']}/messages"
    try:
        turns = api_client.request("GET", path, token=token)["items"]
    except api_client.APIError as error:
        show_protected_error(error)
        return

    if notice := st.session_state.pop("chat_notice", None):
        st.error(notice)

    history = st.container(key="chat_history")
    with history:
        if not turns:
            st.info(f"아직 대화가 없어요. {idol_name}에게 첫 메시지를 보내 보세요.")
        for turn in turns:
            show_turn(turn, idol_name)

    input_slot = st.empty()
    if message := input_slot.chat_input(
        f"{idol_name}에게 메시지 보내기", key=f"chat_{profile['idol_number']}"
    ):
        # 요청 중인 메시지를 표시하고 입력창을 잠시 치운다.
        input_slot.empty()
        with history, st.chat_message("user"):
            st.text(message)
        try:
            with history, st.chat_message(idol_name, avatar=":material/auto_awesome:"):
                with st.spinner(
                    f"{idol_name}이 답변을 준비 중이에요. 사진 요청은 시간이 더 걸릴 수 있어요.",
                    show_time=True,
                ):
                    api_client.request(
                        "POST",
                        path,
                        token=token,
                        body={"message": message},
                        timeout=api_client.CHAT_TIMEOUT,
                    )
        except api_client.APIError as error:
            if error.status == 401:
                show_protected_error(error)
            st.session_state["chat_notice"] = (
                "답변이 늦어지고 있어요. 잠시 후 지난 대화를 확인해 주세요."
                if error.timed_out
                else str(error)
            )
        st.rerun()


def show_schedules(profile: dict[str, Any]) -> None:
    try:
        schedules = api_client.request(
            "GET", "/schedules", params={"idol_number": profile["idol_number"]}
        )["items"]
    except api_client.APIError as error:
        st.error(str(error))
        return

    if not schedules:
        st.info("등록된 일정이 없어요.")
        return

    for schedule in schedules:
        with st.container(border=True):
            st.markdown(f"**{schedule['title']}**")
            st.caption(
                f"{schedule['kind']} · {schedule['starts_at'].replace('T', ' ')} (한국 시각)"
            )


def show_memories(token: str, names: dict[int, str]) -> None:
    if st.session_state.pop("memo_deleted", False):
        st.success("메모를 지웠어요.")
    try:
        memories = api_client.request("GET", "/memories", token=token)["items"]
    except api_client.APIError as error:
        show_protected_error(error)
        return

    if not memories:
        st.info("아직 저장된 메모가 없어요.")
        return

    for memo in memories:
        with st.container(border=True):
            details, action = st.columns([4, 1], vertical_alignment="center")
            details.caption(names.get(memo["idol_number"], "아이돌"))
            details.text(memo["content"])
            if action.button("삭제", key=f"delete_memo_{memo['memory_number']}"):
                try:
                    api_client.request(
                        "DELETE", f"/memories/{memo['memory_number']}", token=token
                    )
                except api_client.APIError as error:
                    show_protected_error(error)
                else:
                    st.session_state["memo_deleted"] = True
                    st.rerun()


token = st.session_state.get("token")
if not token:
    st.stop()

st.html(FAN_STYLE)
try:
    idols = api_client.request("GET", "/idols")["items"]
except api_client.APIError as error:
    st.error(str(error))
    st.stop()

if not idols:
    st.info("등록된 아이돌이 없어요.")
    st.stop()

names = {idol["idol_number"]: idol["name"] for idol in idols}
idol_numbers = list(names)
with st.container(key="idol_profile", border=True):
    portrait, details = st.columns([1, 2], vertical_alignment="center")
    with details:
        idol_number = st.selectbox(
            "아이돌 선택",
            idol_numbers,
            index=idol_numbers.index(4) if 4 in idol_numbers else 0,
            format_func=names.__getitem__,
            key="fan_idol",
        )
        try:
            profile = api_client.request("GET", f"/idols/{idol_number}")
        except api_client.APIError as error:
            st.error(str(error))
            st.stop()
        st.title(profile["name"])
        st.write(profile["world"])
        st.caption(profile["catchphrase"])
    portrait.image(api_client.image_url(profile["image_url"]), width="stretch")

chat_tab, schedule_tab, memo_tab = st.tabs(["대화", "일정", "메모"])
with chat_tab:
    show_chat(token, profile)
with schedule_tab:
    show_schedules(profile)
with memo_tab:
    show_memories(token, names)
