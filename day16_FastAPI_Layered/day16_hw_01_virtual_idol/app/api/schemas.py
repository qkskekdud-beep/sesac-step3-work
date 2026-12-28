from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field


def _validate_number_format(value: str | int) -> str | int:
    if isinstance(value, str) and not (value.isascii() and value.isdecimal()):
        raise ValueError("아이돌 번호는 1 이상의 정수여야 합니다.")
    return value


IdolNumber = Annotated[int, Field(ge=1), BeforeValidator(_validate_number_format)]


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
