import logging
import sqlite3
from collections.abc import AsyncGenerator
from contextlib import aclosing
from datetime import datetime
from typing import Any

from anyio import CancelScope, to_thread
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


def _prepare(
    connection: sqlite3.Connection,
    user_number: int,
    profile: dict[str, Any],
    message: str,
) -> tuple[ChatContext, list[BaseMessage]]:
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

    return context, messages


PHOTO_UNAVAILABLE = "사진은 지금 보내지 못했어. 잠시 뒤 다시 부탁해 줘."
TOOL_STATUS = {
    "find_schedule": "일정을 찾고 있습니다",
    "remember_fan": "팬의 이야기를 기억하고 있습니다",
    "send_photo": "사진을 그리고 있습니다",
}


def _deliver_photo(context: ChatContext) -> str | None:
    photo = context.photo
    if photo and photo_store.deliver_photo(
        context.connection,
        photo.reservation_id,
        context.user_number,
        datetime.now(SEOUL),
    ):
        return f"/photos/{photo.path.name}"
    return None


def _save_turn(
    context: ChatContext, message: str, reply: str, image_url: str | None
) -> None:
    for memo in context.pending_memories:
        memory_store.add_memory(
            context.connection, context.user_number, context.idol_number, memo
        )
    chat_store.add_turn(
        context.connection,
        context.user_number,
        context.idol_number,
        message,
        reply,
        image_url,
    )


def _discard_photo(context: ChatContext) -> None:
    if context.photo is None:
        return
    with context.connection:
        photo_store.discard_turn_photo(context.connection, context.photo.reservation_id)
    try:
        context.photo.path.unlink(missing_ok=True)
    except OSError:
        logger.warning("전달하지 못한 사진 파일 정리 실패")


def send_message(
    agent: Agent | None,
    connection: sqlite3.Connection,
    user_number: int,
    profile: dict[str, Any],
    message: str,
) -> dict[str, str | None]:
    if agent is None:
        raise ChatUnavailableError
    context, messages = _prepare(connection, user_number, profile, message)
    photo_saved = False
    try:
        reply = _invoke_agent(agent, context, messages)
        with connection:
            image_url = _deliver_photo(context)
            if context.photo and image_url is None:
                reply = PHOTO_UNAVAILABLE
            _save_turn(context, message, reply, image_url)
        photo_saved = image_url is not None
        return {"reply": reply, "image_url": image_url}
    finally:
        if not photo_saved:
            _discard_photo(context)


def _confirm_stream_photo(context: ChatContext) -> str | None:
    with context.connection:
        return _deliver_photo(context)


def _save_stream_turn(
    context: ChatContext, message: str, reply: str, image_url: str | None
) -> None:
    with context.connection:
        _save_turn(context, message, reply, image_url)


async def stream_message(
    agent: Agent,
    connection: sqlite3.Connection,
    user_number: int,
    profile: dict[str, Any],
    message: str,
) -> AsyncGenerator[tuple[str, dict[str, str | None]]]:
    context, messages = await to_thread.run_sync(
        _prepare, connection, user_number, profile, message
    )
    parts: list[str] = []
    image_url = None
    photo_checked = saved = False
    pending_tools: set[str] = set()
    events = agent.astream(
        {"messages": messages},
        context=context,
        stream_mode=["messages", "updates"],
        version="v2",
    )
    try:
        async with aclosing(events):
            while True:
                # 동기 도구가 DB를 사용하는 중이면 연결이 끊겨도 그 작업부터 마친다.
                with CancelScope(shield=bool(pending_tools)):
                    part = await anext(events, None)
                if part is None:
                    break
                if part["type"] == "messages":
                    chunk, metadata = part["data"]
                    if metadata.get("langgraph_node") == "model" and isinstance(
                        chunk, AIMessage
                    ):
                        if chunk.text and not (photo_checked and image_url is None):
                            parts.append(chunk.text)
                            yield "text_chunk", {"text": chunk.text}
                    continue

                update = part["data"]
                for tool_result in (update.get("tools") or {}).get("messages", []):
                    pending_tools.discard(tool_result.tool_call_id)
                if context.photo and not photo_checked:
                    image_url = await to_thread.run_sync(_confirm_stream_photo, context)
                    photo_checked = True
                    if image_url is None:
                        parts.append(PHOTO_UNAVAILABLE)
                        yield "text_chunk", {"text": PHOTO_UNAVAILABLE}
                for answer in (update.get("model") or {}).get("messages", []):
                    if isinstance(answer, AIMessage):
                        for call in answer.tool_calls:
                            pending_tools.add(call["id"])
                            if call["name"] in TOOL_STATUS:
                                yield "status", {"message": TOOL_STATUS[call["name"]]}

        reply = "".join(parts)
        if not reply.strip():
            raise ChatUnavailableError
        await to_thread.run_sync(_save_stream_turn, context, message, reply, image_url)
        saved = image_url is not None
        yield "done", {"image_url": image_url}
    finally:
        if context.photo and not saved:
            with CancelScope(shield=True):
                await to_thread.run_sync(_discard_photo, context)
