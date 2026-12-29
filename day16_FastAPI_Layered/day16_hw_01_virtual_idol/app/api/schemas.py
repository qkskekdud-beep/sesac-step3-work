from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    Field,
    StringConstraints,
)


def _validate_number_format(value: str | int) -> str | int:
    if isinstance(value, str) and not (value.isascii() and value.isdecimal()):
        raise ValueError("번호는 1 이상의 정수여야 합니다.")
    return value


def _validate_password(value: str) -> str:
    if not value.strip():
        raise ValueError("비밀번호를 입력해야 합니다.")
    return value


def _validate_schedule_time(value: str) -> str:
    datetime.fromisoformat(value)
    return value


IdolNumber = Annotated[int, Field(ge=1), BeforeValidator(_validate_number_format)]
MemoryNumber = Annotated[int, Field(ge=1), BeforeValidator(_validate_number_format)]
RequiredText = Annotated[
    str, StringConstraints(strict=True, strip_whitespace=True, min_length=1)
]
PasswordText = Annotated[
    str, StringConstraints(strict=True), AfterValidator(_validate_password)
]
ScheduleTime = Annotated[
    str,
    StringConstraints(
        strict=True, pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}$"
    ),
    AfterValidator(_validate_schedule_time),
]


class ErrorResponse(BaseModel):
    detail: str


class IdolSummary(BaseModel):
    idol_number: int
    name: str
    image_url: str


class IdolProfile(IdolSummary):
    age: int
    personality: str
    speaking_style: str
    world: str
    look: str
    likes: list[str]
    catchphrase: str


class IdolList(BaseModel):
    items: list[IdolSummary]


class Schedule(BaseModel):
    schedule_number: int
    idol_number: int
    title: str
    kind: str
    starts_at: str


class ScheduleList(BaseModel):
    items: list[Schedule]


class LoginRequest(BaseModel):
    username: RequiredText
    password: PasswordText


class RegisterRequest(LoginRequest):
    nickname: RequiredText


class MemberSummary(BaseModel):
    nickname: str
    role: Literal["fan", "manager"]


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"]


class Memory(BaseModel):
    memory_number: int
    idol_number: int
    content: str


class MemoryList(BaseModel):
    items: list[Memory]


class ScheduleCreate(BaseModel):
    idol_number: Annotated[int, Field(strict=True, ge=1)]
    title: RequiredText
    kind: RequiredText
    starts_at: ScheduleTime


class ChatRequest(BaseModel):
    message: RequiredText


class ChatReply(BaseModel):
    reply: str
    image_url: str | None


class ChatTurn(ChatReply):
    message: str


class ChatHistory(BaseModel):
    items: list[ChatTurn]
