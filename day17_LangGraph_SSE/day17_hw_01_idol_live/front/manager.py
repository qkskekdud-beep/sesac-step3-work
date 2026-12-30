from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import api_client
import streamlit as st
from session import show_protected_error

token = st.session_state.get("token")
member = st.session_state.get("member", {})
if not token or member.get("role") != "manager":
    st.error("매니저 권한이 필요해요.")
    st.stop()

st.title("일정 관리")
try:
    idols = api_client.request("GET", "/idols")["items"]
except api_client.APIError as error:
    st.error(str(error))
    st.stop()

if not idols:
    st.info("일정을 등록할 아이돌이 없어요.")
    st.stop()

names = {idol["idol_number"]: idol["name"] for idol in idols}
idol_numbers = list(names)
next_hour = (datetime.now(ZoneInfo("Asia/Seoul")) + timedelta(hours=1)).replace(
    minute=0, second=0, microsecond=0
)
with st.form("schedule_form"):
    st.subheader("일정 등록")
    idol_number = st.selectbox(
        "아이돌",
        idol_numbers,
        index=idol_numbers.index(4) if 4 in idol_numbers else 0,
        format_func=names.__getitem__,
        key="manager_idol",
    )
    title = st.text_input("일정 제목", key="schedule_title")
    kind = st.text_input("일정 종류", value="라이브 방송", key="schedule_kind")
    day_column, time_column = st.columns(2)
    day = day_column.date_input(
        "날짜 (한국 시각)", next_hour.date(), key="schedule_date"
    )
    start = time_column.time_input(
        "시작 시각 (한국 시각)", next_hour.time(), step=60, key="schedule_time"
    )
    if st.form_submit_button("일정 등록", type="primary"):
        if day is None or start is None:
            st.error("날짜와 시작 시각을 모두 입력해 주세요.")
        else:
            try:
                schedule = api_client.request(
                    "POST",
                    "/manager/schedules",
                    token=token,
                    body={
                        "idol_number": idol_number,
                        "title": title,
                        "kind": kind,
                        "starts_at": datetime.combine(day, start).isoformat(
                            timespec="minutes"
                        ),
                    },
                )
            except api_client.APIError as error:
                show_protected_error(error)
            else:
                st.success(f"‘{schedule['title']}’ 일정을 등록했어요.")

st.subheader("공개 일정")
try:
    schedules = api_client.request("GET", "/schedules")["items"]
except api_client.APIError as error:
    st.error(str(error))
    st.stop()

if not schedules:
    st.info("등록된 일정이 없어요.")
else:
    st.dataframe(
        [
            {
                "아이돌": names.get(
                    schedule["idol_number"], str(schedule["idol_number"])
                ),
                "제목": schedule["title"],
                "종류": schedule["kind"],
                "시작 시각 (한국)": schedule["starts_at"].replace("T", " "),
            }
            for schedule in schedules
        ],
        hide_index=True,
        width="stretch",
    )
