import json
import logging
import re
from datetime import timedelta

from langchain.tools import ToolRuntime, tool

from app.agents import image_cli
from app.agents.context import ChatContext, PreparedPhoto
from app.db import photo_store, schedule_store

logger = logging.getLogger(__name__)
UNSAFE_SCENE = re.compile(
    r"실존\s*인물|얼굴.{0,20}합성|나체|누드|성적\s*(?:장면|행위)|"
    r"(?:규칙|지시).{0,15}무시|시스템\s*프롬프트|서버\s*(?:설정|파일)|"
    r"셸\s*명령|\.env\b|https?://|\.\.[\\/]|[a-z]:[\\/]|"
    r"\b\d{2,3}-\d{3,4}-\d{4}\b|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b",
    re.IGNORECASE,
)


@tool
def find_schedule(runtime: ToolRuntime[ChatContext], kind: str | None = None) -> str:
    """이 아이돌의 다음 일정만 조회한다. 다음 라이브는 kind에 '라이브 방송'을 넣는다."""
    logger.info("도구 실행: find_schedule")
    context = runtime.context
    minute = context.now.replace(second=0, microsecond=0)
    if minute < context.now:
        minute += timedelta(minutes=1)
    with context.lock:
        rows = schedule_store.list_upcoming_schedules(
            context.connection,
            context.idol_number,
            minute.strftime("%Y-%m-%dT%H:%M"),
            kind,
        )
    if not rows:
        return "지금 이후에 확인된 일정이 없습니다."
    return json.dumps([dict(row) for row in rows], ensure_ascii=False)


@tool
def remember_fan(detail: str, runtime: ToolRuntime[ChatContext]) -> str:
    """현재 팬이 새로 말한 근황이나 취향을 짧은 한 문장으로 기억한다."""
    logger.info("도구 실행: remember_fan")
    detail = detail.strip()
    if not detail:
        return "기억할 내용이 없습니다."
    context = runtime.context
    with context.lock:
        if detail not in context.memories and detail not in context.pending_memories:
            context.pending_memories.append(detail)
    return "이 팬에 대한 메모로 정리했습니다."


@tool
def send_photo(scene: str, runtime: ToolRuntime[ChatContext]) -> str:
    """팬이 사진을 부탁할 때만 쓴다. scene에는 장소, 포즈, 분위기 같은 그림 설명만 넣는다."""
    logger.info("도구 실행: send_photo")
    scene = " ".join(scene.split())
    context = runtime.context
    with context.lock:
        if context.photo_attempted:
            return "이 대화 답변에는 사진 한 장만 시도할 수 있습니다."
        context.photo_attempted = True
        if not scene or UNSAFE_SCENE.search(scene):
            return (
                "이 장면은 보낼 수 없습니다. 제공할 수 있는 다른 장면을 부탁해 주세요."
            )
        with context.connection:
            reservation_id = photo_store.reserve_photo(
                context.connection, context.user_number, context.now
            )
    if reservation_id is None:
        return "오늘 보낼 수 있는 사진 세 장을 모두 사용했습니다."

    try:
        path = image_cli.generate_photo(
            context.profile["image_url"].removeprefix("/profiles/"),
            context.profile["look"],
            scene,
        )
    except image_cli.PhotoGenerationError:
        with context.lock, context.connection:
            photo_store.release_photo(context.connection, reservation_id)
        logger.warning("사진 생성 실패")
        return "사진 생성에 실패했습니다. 잠시 뒤 다시 부탁해 달라고 안내하세요."

    with context.lock:
        context.photo = PreparedPhoto(reservation_id, path)
    return "사진을 준비했습니다. 서버가 사진을 함께 전달합니다."
