from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import aclosing
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Path
from fastapi.sse import EventSourceResponse, ServerSentEvent

from app.api.deps import CurrentMemberDep
from app.api.schemas import (
    ChatHistory,
    ChatReply,
    ChatRequest,
    ErrorResponse,
    IdolNumber,
)
from app.core.deps import AgentDep, ConnectionDep
from app.services import chat_service, idol_service

router = APIRouter(
    prefix="/chats",
    tags=["대화"],
    responses={
        401: {"model": ErrorResponse, "description": "토큰 누락·오류·만료"},
        404: {"model": ErrorResponse, "description": "해당 아이돌 없음"},
        422: {
            "model": ErrorResponse,
            "description": "아이돌 번호 또는 메시지 형식 오류",
        },
    },
)


def _get_profile(connection: ConnectionDep, idol_number: int) -> dict[str, Any]:
    profile = idol_service.find_idol(connection, idol_number)
    if profile is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.")
    return profile


@router.post("/{idol_number}/messages")
def send_message(
    idol_number: Annotated[IdolNumber, Path()],
    body: ChatRequest,
    connection: ConnectionDep,
    member: CurrentMemberDep,
    agent: AgentDep,
) -> ChatReply:
    """선택한 아이돌의 답과 사진 주소를 받고 대화에 기록한다."""
    profile = _get_profile(connection, idol_number)
    try:
        result = chat_service.send_message(
            agent, connection, member["user_number"], profile, body.message
        )
    except chat_service.ChatUnavailableError as error:
        raise HTTPException(
            status_code=500,
            detail="아이돌의 답을 받지 못했습니다. 잠시 뒤 다시 시도해 주세요.",
        ) from error
    return ChatReply.model_validate(result)


@router.get("/{idol_number}/messages")
def read_messages(
    idol_number: Annotated[IdolNumber, Path()],
    connection: ConnectionDep,
    member: CurrentMemberDep,
) -> ChatHistory:
    """내 계정과 선택한 아이돌의 대화를 오래된 것부터 조회한다."""
    _get_profile(connection, idol_number)
    items = chat_service.read_history(connection, member["user_number"], idol_number)
    return ChatHistory.model_validate({"items": items})


ChatEvents = AsyncGenerator[tuple[str, dict[str, str | None]]]


async def _stream_events(
    idol_number: Annotated[IdolNumber, Path()],
    body: ChatRequest,
    member: CurrentMemberDep,
    connection: ConnectionDep,
    agent: AgentDep,
) -> AsyncIterator[ChatEvents]:
    profile = _get_profile(connection, idol_number)
    if agent is None:
        raise HTTPException(
            status_code=500,
            detail="아이돌의 답을 받지 못했습니다. 잠시 뒤 다시 시도해 주세요.",
        )
    async with aclosing(
        chat_service.stream_message(
            agent, connection, member["user_number"], profile, body.message
        )
    ) as events:
        yield events


@router.post("/{idol_number}/messages/stream", response_class=EventSourceResponse)
async def stream_messages(
    events: Annotated[ChatEvents, Depends(_stream_events)],
) -> AsyncIterator[ServerSentEvent]:
    """도구 안내, 답변 조각, 저장 완료를 차례로 전달한다."""
    async for name, data in events:
        yield ServerSentEvent(event=name, data=data)
