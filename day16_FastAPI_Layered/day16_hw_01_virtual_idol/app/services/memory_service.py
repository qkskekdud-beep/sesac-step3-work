import sqlite3
from typing import Any

from app.db import memory_store


def list_memories(
    connection: sqlite3.Connection, user_number: int
) -> list[dict[str, Any]]:
    return [dict(row) for row in memory_store.list_memories(connection, user_number)]


def delete_memory(
    connection: sqlite3.Connection, user_number: int, memory_number: int
) -> bool:
    with connection:
        return memory_store.delete_memory(connection, user_number, memory_number)
