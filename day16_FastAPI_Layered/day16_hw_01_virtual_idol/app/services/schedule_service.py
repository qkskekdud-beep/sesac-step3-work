import sqlite3
from typing import Any

from app.db import schedule_store


def list_schedules(
    connection: sqlite3.Connection,
    idol_number: int | None,
    month: str | None,
) -> list[dict[str, Any]]:
    return [
        dict(row)
        for row in schedule_store.list_schedules(connection, idol_number, month)
    ]
