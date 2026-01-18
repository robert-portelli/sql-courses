# tests/lib/integration/test_db_client.py
from __future__ import annotations

import pytest

from lib.db_client import DatabaseClient, PostgresCommandRunner


def test_execute_and_fetchone_returns_dict(fx_table_name: str) -> None:
    with DatabaseClient() as db:
        db.execute(f'CREATE TABLE "{fx_table_name}" (id SERIAL PRIMARY KEY, name TEXT)')
        db.execute(f'INSERT INTO "{fx_table_name}" (name) VALUES (%s)', ("Alpha",))

        row = db.fetchone(
            f'SELECT name FROM "{fx_table_name}" WHERE name = %s',
            ("Alpha",),
        )

        assert row == {"name": "Alpha"}


def test_fetchall_returns_list_of_dicts(fx_table_name: str) -> None:
    with DatabaseClient() as db:
        db.execute(f'CREATE TABLE "{fx_table_name}" (id SERIAL PRIMARY KEY, code TEXT)')
        for code in ("A1", "B2", "C3"):
            db.execute(f'INSERT INTO "{fx_table_name}" (code) VALUES (%s)', (code,))

        rows = db.fetchall(f'SELECT code FROM "{fx_table_name}" ORDER BY id')

        assert [r["code"] for r in rows] == ["A1", "B2", "C3"]


def test_context_rolls_back_on_exception(fx_table_name: str) -> None:
    class Boom(Exception):
        pass

    with pytest.raises(Boom):
        with DatabaseClient() as db:
            db.execute(
                f'CREATE TABLE "{fx_table_name}" (id SERIAL PRIMARY KEY, name TEXT)',
            )
            db.execute(
                f'INSERT INTO "{fx_table_name}" (name) VALUES (%s)',
                ("RollbackMe",),
            )
            raise Boom()

    with DatabaseClient() as db:
        row = db.fetchone(
            """
            SELECT EXISTS (
              SELECT 1
              FROM information_schema.tables
              WHERE table_name = %s
            ) AS exists
            """,
            (fx_table_name,),
        )
        assert row == {"exists": False}


def test_db_cmd_and_db_cmds_use_shared_connection(fx_table_name: str) -> None:
    runner = PostgresCommandRunner()

    def create_table(db: DatabaseClient) -> None:
        db.execute(f'CREATE TABLE "{fx_table_name}" (id SERIAL PRIMARY KEY)')

    def table_exists(db: DatabaseClient) -> bool:
        row = db.fetchone(
            """
            SELECT EXISTS (
              SELECT 1
              FROM information_schema.tables
              WHERE table_name = %s
            ) AS exists
            """,
            (fx_table_name,),
        )
        assert row is not None
        return bool(row["exists"])

    results = runner.db_cmds(create_table, table_exists)
    assert results == [None, True]
