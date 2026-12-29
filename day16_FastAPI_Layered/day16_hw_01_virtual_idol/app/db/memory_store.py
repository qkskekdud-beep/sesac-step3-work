import sqlite3


def add_memory(
    connection: sqlite3.Connection, user_number: int, idol_number: int, content: str
) -> None:
    connection.execute(
        """
        INSERT INTO memories (user_number, idol_number, content)
        SELECT :user_number, :idol_number, :content
        WHERE NOT EXISTS (
            SELECT 1 FROM memories
            WHERE user_number = :user_number AND idol_number = :idol_number
              AND content = :content
        )
        """,
        {"user_number": user_number, "idol_number": idol_number, "content": content},
    )


def list_idol_memos(
    connection: sqlite3.Connection, user_number: int, idol_number: int
) -> list[str]:
    return [
        row["content"]
        for row in connection.execute(
            """
            SELECT content FROM memories
            WHERE user_number = ? AND idol_number = ?
            ORDER BY memory_number
            """,
            (user_number, idol_number),
        )
    ]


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
