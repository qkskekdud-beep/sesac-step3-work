import sqlite3


def add_schedule(
    connection: sqlite3.Connection,
    idol_number: int,
    title: str,
    kind: str,
    starts_at: str,
) -> sqlite3.Row | None:
    return connection.execute(
        """
        INSERT INTO schedules (idol_number, title, kind, starts_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (idol_number, starts_at) DO NOTHING
        RETURNING schedule_number, idol_number, title, kind, starts_at
        """,
        (idol_number, title, kind, starts_at),
    ).fetchone()


def list_schedules(
    connection: sqlite3.Connection,
    idol_number: int | None,
    month: str | None,
) -> list[sqlite3.Row]:
    conditions: list[str] = []
    parameters: list[str] = []
    if idol_number is not None:
        conditions.append("idol_number = ?")
        parameters.append(str(idol_number))
    if month is not None:
        conditions.append("starts_at LIKE ?")
        parameters.append(f"{month}-%")

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    return connection.execute(
        f"""
        SELECT schedule_number, idol_number, title, kind, starts_at
        FROM schedules
        {where}
        ORDER BY starts_at, schedule_number
        """,
        parameters,
    ).fetchall()
