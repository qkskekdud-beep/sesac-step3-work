import sqlite3
from collections.abc import Iterator
from contextlib import closing
from typing import Annotated

from fastapi import Depends

from app.db.connection import open_connection


def get_connection() -> Iterator[sqlite3.Connection]:
    with closing(open_connection()) as connection:
        yield connection


ConnectionDep = Annotated[sqlite3.Connection, Depends(get_connection)]
