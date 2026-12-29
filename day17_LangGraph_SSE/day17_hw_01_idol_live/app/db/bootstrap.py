import json
import logging
from contextlib import closing

from app.core.config import DATA_DIR
from app.db.connection import open_connection

logger = logging.getLogger(__name__)


def initialize_database() -> None:
    with closing(open_connection()) as connection, connection:
        # 테이블 생성과 초기 데이터 입력을 함께 커밋한다.
        connection.execute("BEGIN IMMEDIATE")
        table_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM sqlite_master
            WHERE type = 'table' AND name IN ('idols', 'schedules')
            """
        ).fetchone()[0]
        if table_count == 2:
            return

        idols = json.loads((DATA_DIR / "idols.json").read_text(encoding="utf-8"))
        schedules = json.loads(
            (DATA_DIR / "schedules.json").read_text(encoding="utf-8")
        )
        connection.execute(
            """
            CREATE TABLE idols (
                idol_number INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                image TEXT NOT NULL,
                age INTEGER NOT NULL,
                personality TEXT NOT NULL,
                speaking_style TEXT NOT NULL,
                world TEXT NOT NULL,
                look TEXT NOT NULL,
                likes TEXT NOT NULL,
                catchphrase TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE schedules (
                schedule_number INTEGER PRIMARY KEY,
                idol_number INTEGER NOT NULL REFERENCES idols(idol_number),
                title TEXT NOT NULL,
                kind TEXT NOT NULL,
                starts_at TEXT NOT NULL,
                UNIQUE (idol_number, starts_at)
            )
            """
        )
        connection.executemany(
            """
            INSERT INTO idols (
                idol_number, name, image, age, personality, speaking_style,
                world, look, likes, catchphrase
            )
            VALUES (
                :idol_number, :name, :image, :age, :personality, :speaking_style,
                :world, :look, :likes, :catchphrase
            )
            """,
            (
                {**idol, "likes": json.dumps(idol["likes"], ensure_ascii=False)}
                for idol in idols
            ),
        )
        connection.executemany(
            """
            INSERT INTO schedules (schedule_number, idol_number, title, kind, starts_at)
            VALUES (:schedule_number, :idol_number, :title, :kind, :starts_at)
            """,
            schedules,
        )
    logger.info("아이돌 %d명과 일정 %d개를 초기화했습니다", len(idols), len(schedules))
