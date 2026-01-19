"""
PostgreSQL client helpers for this repository.

This module provides:

- `DatabaseClient`: a small context-managed wrapper around a psycopg connection that
  standardizes connection setup and transaction handling for simple scripts and tests.

- `PostgresCommandRunner`: a thin runner that executes one or more callables against
  a single `DatabaseClient` connection, which is useful for test fixtures (setup/teardown)
  and small batches of related SQL operations.

Configuration
-------------
This module is container-friendly: it reads the database DSN from the environment
variable `DATABASE_URL`. In this repo, Docker Compose sets `DATABASE_URL` differently
for the dev profile vs the ephemeral test profile, so the Python code does not need
a "mode" flag.

Design constraints
------------------
- Prefer parameterized SQL (`cur.execute(sql, params)`) for all user/data inputs.
- Keep the API minimal: `execute`, `fetchall`, `fetchone`.
- Ensure transactions are consistent:
  - On success: commit once on context exit.
  - On error: rollback once on context exit.
"""

from __future__ import annotations

import os
from collections.abc import Iterable, Sequence
from typing import Any

import psycopg
from psycopg.rows import dict_row

from lib.logger import get_logger

logger = get_logger(__name__)


class DatabaseClient:
    """
    Context-managed PostgreSQL client using psycopg.

    Policy:
    - DSN is read from DATABASE_URL.
    - A context manager scope represents a transaction:
      - commit on success
      - rollback on exception
    - fetch methods return dict rows.
    """

    def __init__(self) -> None:
        try:
            self.dsn = os.environ["DATABASE_URL"]
        except KeyError as exc:
            raise RuntimeError("DATABASE_URL is not set") from exc

        self.conn: psycopg.Connection[Any] | None = None

    def __enter__(self) -> DatabaseClient:
        # Open connection; default autocommit is False (transactional).
        self.conn = psycopg.connect(self.dsn)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self.conn is None:
            return

        # Transaction boundary for the with-block
        try:
            if exc_type is None:
                self.conn.commit()
            else:
                self.conn.rollback()
        finally:
            self.conn.close()

    @staticmethod
    def quote_ident(ident: str) -> str:
        """
        Quote a SQL identifier safely.

        Supports qualified identifiers (schema.table) by quoting each component.
        """
        parts = ident.split(".")
        quoted = ['"' + p.replace('"', '""') + '"' for p in parts]
        return ".".join(quoted)

    def execute(self, query: str, params: Sequence[Any] | None = None) -> None:
        """
        Execute a statement within the current transaction.

        No implicit commit here; commit/rollback is handled by __exit__.
        """
        assert self.conn is not None
        with self.conn.cursor() as cur:
            cur.execute(query, params or ())

    def fetchall(
        self,
        query: str,
        params: Sequence[Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Execute a SELECT query and return all rows as dicts.
        """
        assert self.conn is not None
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params or ())
            return list(cur.fetchall())

    def fetchone(
        self,
        query: str,
        params: Sequence[Any] | None = None,
    ) -> dict[str, Any] | None:
        """
        Execute a SELECT query and return the first row as a dict.
        """
        assert self.conn is not None
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params or ())
            row = cur.fetchone()
            return None if row is None else dict(row)

    def execute_insert(
        self,
        table: str,
        fields: list[str],
        values: Iterable[tuple[Any, ...]],
    ) -> None:
        """
        Insert one or more rows using a parameterized INSERT statement.

        `table` may be qualified ("schema.table").
        `fields` should be unquoted names; quoting is applied here.
        """
        assert self.conn is not None

        quoted_table = self.quote_ident(table)
        quoted_fields = ", ".join(self.quote_ident(f) for f in fields)
        placeholders = ", ".join(["%s"] * len(fields))
        query = f"INSERT INTO {quoted_table} ({quoted_fields}) VALUES ({placeholders})"

        vals = list(values)
        if not vals:
            return

        with self.conn.cursor() as cur:
            if len(vals) == 1:
                cur.execute(query, vals[0])
            else:
                cur.executemany(query, vals)


class PostgresCommandRunner:
    """
    Execute one or more callables using a shared DatabaseClient connection/transaction.
    """

    def __init__(self) -> None:
        self.db_client = DatabaseClient()

    def db_cmd(self, cmd):
        with self.db_client as db:
            return cmd(db)

    def db_cmds(self, *cmds):
        with self.db_client as db:
            return [cmd(db) for cmd in cmds]
