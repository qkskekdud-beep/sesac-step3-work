import sqlite3
from typing import Any

from app.db import idol_store, schedule_store


class IdolNotFoundError(LookupError):
    """일정을 등록할 아이돌이 없을 때 발생한다."""


def create_schedule(
    connection: sqlite3.Connection,
    idol_number: int,
    title: str,
    kind: str,
    starts_at: str,
) -> dict[str, Any] | None:
    if idol_store.find_idol(connection, idol_number) is None:
        raise IdolNotFoundError(idol_number)

    with connection:
        schedule = schedule_store.add_schedule(
            connection, idol_number, title, kind, starts_at
        )
    return dict(schedule) if schedule is not None else None


def list_schedules(
    connection: sqlite3.Connection,
    idol_number: int | None,
    month: str | None,
) -> list[dict[str, Any]]:
    return [
        dict(row)
        for row in schedule_store.list_schedules(connection, idol_number, month)
    ]
