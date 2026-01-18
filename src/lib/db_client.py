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
from typing import Any, Callable
from collections.abc import Mapping, Sequence

import psycopg
from psycopg.rows import dict_row

from lib.logger import get_logger

logger = get_logger(__name__)


class DatabaseClient:
    """
    Context-managed PostgreSQL client backed by psycopg.

    Responsibilities:
    - Resolve the DSN from `DATABASE_URL`.
    - Open a database connection on entry.
    - Provide small query helpers (`execute`, `fetchall`, `fetchone`).
    - Manage transactions consistently:
      - commit on successful exit
      - rollback on exception

    Notes:
    - The dev vs test database selection is handled by the runtime environment
      (Docker Compose profiles) via `DATABASE_URL`.
    """

    def __init__(self) -> None:
        """
        Initialize the client.

        Reads `DATABASE_URL` and stores it as `self.dsn`. Connection is created in
        `__enter__` so that the object can be constructed without side effects.
        """
        # Configuration comes from the environment so this module stays
        # agnostic about "dev" vs "test" and works in CI.
        try:
            self.dsn = os.environ["DATABASE_URL"]
        except KeyError as exc:
            raise RuntimeError("DATABASE_URL is not set") from exc

        # psycopg connection is created when entering the context.
        self.conn: psycopg.Connection | None = None

    def __enter__(self) -> DatabaseClient:
        """
        Open a connection when entering the context.

        Returns:
            DatabaseClient: self, with `self.conn` established.
        """
        # Connection establishment is deferred until context entry
        # to keep object construction cheap and test-friendly.
        self.conn = psycopg.connect(self.dsn)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        """
        Finalize the transaction and close the connection.

        Transaction rules:
        - If an exception occurred in the context block, rollback.
        - Otherwise, commit.

        Always closes the connection if it was opened.
        """
        if not self.conn:
            return

        # Centralized transaction boundary: callers should not generally
        # call commit()/rollback() themselves when using this context manager.
        if exc_type:
            self.conn.rollback()
        else:
            self.conn.commit()

        self.conn.close()

    def execute(
        self,
        query: str,
        params: Sequence[Any] | Mapping[str, Any] | None = None,
    ) -> None:
        """
        Execute a non-returning SQL statement (DDL/DML).

        Args:
            query: SQL statement to execute.
            params: Optional parameters for a parameterized query.

        Notes:
        - This method does not commit. Commit/rollback occurs in `__exit__`.
        """
        assert self.conn is not None  # Ensure a connection exists (must be in-context)

        # Use a short-lived cursor for the operation; context manager ensures close.
        with self.conn.cursor() as cur:
            # Prefer parameterized SQL to avoid injection and quoting bugs.
            cur.execute(query, params or ())

    def fetchall(
        self,
        query: str,
        params: Sequence[Any] | Mapping[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Execute a query and return all rows as dictionaries.

        Args:
            query: SQL SELECT query.
            params: Optional parameters for a parameterized query.

        Returns:
            list[dict[str, Any]]: Each row is a dict keyed by column name.
        """
        assert self.conn is not None  # Ensure a connection exists (must be in-context)

        # dict_row provides dict-like access by column name.
        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params or ())
            rows = cur.fetchall()
            # psycopg returns Row objects; convert to plain dicts to keep the
            # rest of the codebase decoupled from psycopg row types.
            return [dict(r) for r in rows]

    def fetchone(
        self,
        query: str,
        params: Sequence[Any] | Mapping[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """
        Execute a query and return the first row as a dictionary (or None).

        Args:
            query: SQL SELECT query.
            params: Optional parameters for a parameterized query.

        Returns:
            dict[str, Any] | None: One row as a dict keyed by column name, or None.
        """
        assert self.conn is not None  # Ensure a connection exists (must be in-context)

        with self.conn.cursor(row_factory=dict_row) as cur:
            cur.execute(query, params or ())
            row = cur.fetchone()
            if row is None:
                return None
            return dict(row)


DbCommand = Callable[[DatabaseClient], Any]


class PostgresCommandRunner:
    """
    Execute one or more database command callables using a shared connection.

    A "command" is any callable of the form: `cmd(db: DatabaseClient) -> Any`.

    This is useful for:
    - pytest fixtures that need to apply a small sequence of setup SQL statements
      using a single transaction boundary.
    - batch operations where you want one connection and a clean calling style.

    Example:
        runner = PostgresCommandRunner()

        def create_table(db: DatabaseClient) -> None:
            db.execute("CREATE TABLE ...")

        def seed_data(db: DatabaseClient) -> None:
            db.execute("INSERT INTO ...", (...,))

        runner.db_cmds(create_table, seed_data)
    """

    def __init__(self) -> None:
        """
        Initialize the runner with a DatabaseClient.

        Notes:
        - No "mode" flag: dev/test selection is handled by `DATABASE_URL`.
        """
        # Keep a single DatabaseClient instance; each call to db_cmd/db_cmds
        # opens and closes a connection via the DatabaseClient context manager.
        self.db_client = DatabaseClient()

    def db_cmd(self, cmd: DbCommand) -> Any:
        """
        Execute a single command against the database.

        Args:
            cmd: Callable that accepts a `DatabaseClient` and performs SQL.

        Returns:
            Any: Whatever the command returns.
        """
        # Open connection -> run command -> commit/rollback -> close connection.
        with self.db_client as db:
            return cmd(db)

    def db_cmds(self, *cmds: DbCommand) -> list[Any]:
        """
        Execute multiple commands sequentially using a single connection.

        Args:
            *cmds: One or more callables that accept a `DatabaseClient`.

        Returns:
            list[Any]: Return values from each command, in order.
        """
        # One connection for the whole batch; transaction boundary is the
        # outer context manager (commit once on success, rollback on error).
        with self.db_client as db:
            return [cmd(db) for cmd in cmds]
