import sqlite3

from contextlib import contextmanager
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATABASE_PATH = (
    PROJECT_ROOT
    / "data"
    / "database"
    / "eduforge.db"
)

SCHEMA_PATH = (
    Path(__file__).resolve().parent
    / "schema.sql"
)


@contextmanager
def connect(db_path=None):

    path = Path(
        db_path if db_path is not None
        else DATABASE_PATH
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        str(path),
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")

        yield connection

        connection.commit()

    except BaseException:

        connection.rollback()
        raise

    finally:

        connection.close()


def initialize_database(db_path=None):

    schema = SCHEMA_PATH.read_text(
        encoding="utf-8"
    )

    with connect(db_path) as connection:

        connection.executescript(schema)

    return Path(
        db_path if db_path is not None
        else DATABASE_PATH
    )
