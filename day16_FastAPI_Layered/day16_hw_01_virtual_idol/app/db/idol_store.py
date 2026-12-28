import sqlite3


def list_idols(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT idol_number, name, image FROM idols ORDER BY idol_number"
    ).fetchall()


def find_idol(connection: sqlite3.Connection, idol_number: int) -> sqlite3.Row | None:
    # SQLite 정수 범위보다 큰 번호도 조회 결과 없음으로 처리한다.
    return connection.execute(
        """
        SELECT idol_number, name, image, age, personality, speaking_style,
               world, look, likes, catchphrase
        FROM idols
        WHERE idol_number = ?
        """,
        (str(idol_number),),
    ).fetchone()
