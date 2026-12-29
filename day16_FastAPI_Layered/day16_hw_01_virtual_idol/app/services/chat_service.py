import logging
import sqlite3
from datetime import datetime
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from app.agents.context import ChatContext
from app.agents.idol_agent import Agent
from app.core.config import SEOUL
from app.db import chat_store, memory_store, photo_store

logger = logging.getLogger(__name__)
RECENT_TURN_COUNT = 5  # 팬의 메시지와 아이돌의 답을 합쳐 최대 열 개


class ChatUnavailableError(RuntimeError):
    """에이전트가 답을 만들지 못했다."""


def read_history(
    connection: sqlite3.Connection, user_number: int, idol_number: int
) -> list[dict[str, Any]]:
    return [
        dict(row) for row in chat_store.list_turns(connection, user_number, idol_number)
    ]


def _invoke_agent(
    agent: Agent, context: ChatContext, messages: list[BaseMessage]
) -> str:
    try:
        result = agent.invoke({"messages": messages}, context=context)
    except Exception as error:
        logger.warning("대화 모델 실행 실패: %s", type(error).__name__)
        raise ChatUnavailableError from error

    answers = result.get("messages", [])
    if (
        not answers
        or not isinstance(answers[-1], AIMessage)
        or not answers[-1].text.strip()
    ):
        raise ChatUnavailableError
    return answers[-1].text.strip()


def send_message(
    agent: Agent | None,
    connection: sqlite3.Connection,
    user_number: int,
    profile: dict[str, Any],
    message: str,
) -> dict[str, str | None]:
    if agent is None:
        raise ChatUnavailableError

    idol_number = profile["idol_number"]
    context = ChatContext(
        connection=connection,
        user_number=user_number,
        idol_number=idol_number,
        profile=profile,
        memories=memory_store.list_idol_memos(connection, user_number, idol_number),
        now=datetime.now(SEOUL),
    )
    messages: list[BaseMessage] = []
    for turn in chat_store.recent_turns(
        connection, user_number, idol_number, RECENT_TURN_COUNT
    ):
        messages.extend([HumanMessage(turn["message"]), AIMessage(turn["reply"])])
    messages.append(HumanMessage(message))

    photo_saved = False
    try:
        reply = _invoke_agent(agent, context, messages)
        image_url = None
        with connection:
            if context.photo is not None:
                if photo_store.deliver_photo(
                    connection,
                    context.photo.reservation_id,
                    user_number,
                    datetime.now(SEOUL),
                ):
                    image_url = f"/photos/{context.photo.path.name}"
                else:
                    reply = "사진은 지금 보내지 못했어. 잠시 뒤 다시 부탁해 줘."
            for memo in context.pending_memories:
                memory_store.add_memory(connection, user_number, idol_number, memo)
            chat_store.add_turn(
                connection, user_number, idol_number, message, reply, image_url
            )
        photo_saved = image_url is not None
        return {"reply": reply, "image_url": image_url}
    finally:
        if context.photo is not None and not photo_saved:
            with connection:
                photo_store.release_photo(connection, context.photo.reservation_id)
            try:
                context.photo.path.unlink(missing_ok=True)
            except OSError:
                logger.warning("전달하지 못한 사진 파일 정리 실패")
