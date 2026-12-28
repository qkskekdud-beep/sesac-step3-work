import sqlite3


def list_memories(
    connection: sqlite3.Connection, user_number: int
) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT memory_number, idol_number, content
        FROM memories
        WHERE user_number = ?
        ORDER BY memory_number
        """,
        (user_number,),
    ).fetchall()


def delete_memory(
    connection: sqlite3.Connection, user_number: int, memory_number: int
) -> bool:
    result = connection.execute(
        "DELETE FROM memories WHERE user_number = ? AND memory_number = ?",
        (user_number, str(memory_number)),
    )
    return result.rowcount == 1
