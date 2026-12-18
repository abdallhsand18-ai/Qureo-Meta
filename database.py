"""PostgreSQL-first storage for Qureo Meta with safe SQLite fallback/migration."""
from __future__ import annotations

import logging
import os
import re
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterable, Sequence

logger = logging.getLogger("qureo_meta.database")

_DEFAULT_DATA_DIR = (
    os.path.join(os.path.expanduser("~"), ".local", "share", "qureo_meta")
    if os.getenv("PREFIX", "").startswith("/data/data/com.termux/")
    else "/tmp/qureo_meta"
)
_DATA_DIR = os.path.abspath(os.getenv("QUREO_DATA_DIR", _DEFAULT_DATA_DIR))
DB_PATH = os.path.abspath(os.getenv(
    "BOT_DB_PATH",
    os.path.join(_DATA_DIR, "qureo_meta.sqlite3"),
))
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_BACKEND = "postgresql" if DATABASE_URL else "sqlite"
_SCHEMA_READY = False
_SCHEMA_LOCK = threading.Lock()

TABLES = (
    "users",
    "vip_members",
    "admins",
    "settings",
    "audit_logs",
    "research_requests",
    "admin_errors",
    "user_feedback",
    "support_tickets",
    "ai_employees",
    "employee_tasks",
    "roadmap",
    "assistant_notes",
    "channel_posts",
    "user_sessions",
    "conversation_messages",
    "browser_profiles",
)
SERIAL_TABLES = (
    "audit_logs",
    "research_requests",
    "admin_errors",
    "user_feedback",
    "support_tickets",
    "employee_tasks",
    "roadmap",
    "assistant_notes",
    "channel_posts",
    "user_sessions",
    "conversation_messages",
)

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
        first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active'
    )""",
    """CREATE TABLE IF NOT EXISTS vip_members (
        user_id BIGINT PRIMARY KEY, granted_by BIGINT NOT NULL,
        granted_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS admins (
        user_id INTEGER PRIMARY KEY, added_by INTEGER NOT NULL, added_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY, value TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        actor_id INTEGER, action TEXT NOT NULL, details TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS research_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
        phone TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
        created_at TEXT NOT NULL, reviewed_by INTEGER, reviewed_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS admin_errors (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        stage TEXT NOT NULL, title TEXT NOT NULL, details TEXT NOT NULL,
        state TEXT NOT NULL DEFAULT 'new'
    )""",
    """CREATE TABLE IF NOT EXISTS user_feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
        message TEXT NOT NULL, created_at TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'new'
    )""",
    """CREATE TABLE IF NOT EXISTS support_tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
        username TEXT NOT NULL DEFAULT '', message TEXT NOT NULL,
        created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open',
        admin_reply TEXT NOT NULL DEFAULT '', replied_at TEXT NOT NULL DEFAULT ''
    )""",
    """CREATE TABLE IF NOT EXISTS ai_employees (
        employee_key TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 1,
        updated_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS employee_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT, employee_key TEXT NOT NULL,
        created_by INTEGER NOT NULL, task TEXT NOT NULL, status TEXT NOT NULL,
        result TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS roadmap (
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
        details TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'planned',
        created_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS assistant_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        user_id INTEGER NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS channel_posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
        caption TEXT NOT NULL, video_script TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft', created_by INTEGER NOT NULL,
        created_at TEXT NOT NULL, published_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS user_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id BIGINT NOT NULL,
        started_at TEXT NOT NULL, last_activity TEXT NOT NULL,
        ended_at TEXT NOT NULL DEFAULT '', duration_seconds INTEGER NOT NULL DEFAULT 0
    )""",
    """CREATE TABLE IF NOT EXISTS conversation_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id BIGINT NOT NULL,
        direction TEXT NOT NULL, message_type TEXT NOT NULL DEFAULT 'text',
        content TEXT NOT NULL, created_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS browser_profiles (
        user_id BIGINT PRIMARY KEY, encrypted_state TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
)


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://"):]
    return url


class ConnectionAdapter:
    """Keep the existing SQLite-style execute API while using psycopg on Postgres."""

    def __init__(self, raw_connection: Any, backend: str):
        self.raw_connection = raw_connection
        self.backend = backend

    def _translate(self, statement: str) -> str:
        if self.backend == "postgresql":
            return statement.replace("?", "%s")
        return statement

    def execute(self, statement: str, parameters: Sequence[Any] | None = None):
        return self.raw_connection.execute(self._translate(statement), parameters or ())

    def executemany(self, statement: str, parameters: Iterable[Sequence[Any]]):
        translated = self._translate(statement)
        if self.backend == "postgresql":
            cursor = self.raw_connection.cursor()
            cursor.executemany(translated, parameters)
            return cursor
        return self.raw_connection.executemany(translated, parameters)

    def commit(self):
        return self.raw_connection.commit()

    def rollback(self):
        return self.raw_connection.rollback()

    def close(self):
        return self.raw_connection.close()


def _open_connection() -> ConnectionAdapter:
    if DATABASE_URL:
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError(
                "DATABASE_URL is set but psycopg is not installed. "
                "Install psycopg[binary] from requirements.txt."
            ) from exc
        raw = psycopg.connect(
            _normalize_database_url(DATABASE_URL),
            connect_timeout=15,
            application_name="Qureo-Meta",
        )
        return ConnectionAdapter(raw, "postgresql")

    os.makedirs(os.path.dirname(DB_PATH) or ".", mode=0o700, exist_ok=True)
    raw = sqlite3.connect(DB_PATH, timeout=20)
    raw.execute("PRAGMA journal_mode=WAL")
    raw.execute("PRAGMA foreign_keys=ON")
    return ConnectionAdapter(raw, "sqlite")


def _ensure_schema(connection: ConnectionAdapter):
    for statement in SCHEMA:
        if DB_BACKEND == "postgresql":
            statement = re.sub(
                r"\bINTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT\b",
                "BIGSERIAL PRIMARY KEY",
                statement,
                flags=re.IGNORECASE,
            )
        connection.execute(statement)

    if DB_BACKEND == "postgresql":
        connection.execute(
            "ALTER TABLE support_tickets ADD COLUMN IF NOT EXISTS "
            "category TEXT NOT NULL DEFAULT 'customers'"
        )
    else:
        try:
            connection.execute(
                "ALTER TABLE support_tickets ADD COLUMN category "
                "TEXT NOT NULL DEFAULT 'customers'"
            )
        except sqlite3.OperationalError as exc:
            if "duplicate column" not in str(exc).lower():
                raise


@contextmanager
def db_connect():
    global _SCHEMA_READY
    connection = _open_connection()
    try:
        if not _SCHEMA_READY:
            with _SCHEMA_LOCK:
                if not _SCHEMA_READY:
                    _ensure_schema(connection)
                    connection.commit()
                    _SCHEMA_READY = True
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def migrate_legacy_sqlite_to_postgres() -> dict[str, Any]:
    """Copy any existing local SQLite rows once; never delete or modify the source DB."""
    if DB_BACKEND != "postgresql":
        return {"status": "not_needed", "copied_rows": {}}
    if not os.path.isfile(DB_PATH):
        logger.info("No legacy SQLite file found; PostgreSQL will start with a fresh schema.")
        return {"status": "no_legacy_file", "copied_rows": {}}

    source = sqlite3.connect(DB_PATH, timeout=20)
    copied_rows: dict[str, int] = {}
    migration_key = "legacy_sqlite_to_postgres_v1"
    try:
        source_tables = {
            row[0]
            for row in source.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        available_tables = [name for name in TABLES if name in source_tables]

        with db_connect() as target:
            target.execute(
                """CREATE TABLE IF NOT EXISTS qureo_meta_migrations (
                    migration_key TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL
                )"""
            )
            already_done = target.execute(
                "SELECT 1 FROM qureo_meta_migrations WHERE migration_key=?",
                (migration_key,),
            ).fetchone()
            if already_done:
                return {"status": "already_applied", "copied_rows": {}}

            for table in available_tables:
                source_columns = [
                    row[1]
                    for row in source.execute(
                        'PRAGMA table_info("' + table + '")'
                    ).fetchall()
                ]
                target_columns = [
                    row[0]
                    for row in target.execute(
                        """SELECT column_name
                           FROM information_schema.columns
                           WHERE table_schema='public' AND table_name=?
                           ORDER BY ordinal_position""",
                        (table,),
                    ).fetchall()
                ]
                columns = [name for name in source_columns if name in target_columns]
                if not columns:
                    continue

                quoted_columns = ", ".join('"' + name + '"' for name in columns)
                placeholders = ", ".join("?" for _ in columns)
                insert_sql = (
                    'INSERT INTO "' + table + '" (' + quoted_columns + ") VALUES ("
                    + placeholders + ") ON CONFLICT DO NOTHING"
                )
                select_sql = (
                    'SELECT ' + quoted_columns + ' FROM "' + table + '"'
                )
                source_cursor = source.execute(select_sql)
                count = 0
                while True:
                    batch = source_cursor.fetchmany(500)
                    if not batch:
                        break
                    target.executemany(insert_sql, batch)
                    count += len(batch)
                copied_rows[table] = count

            # Keep SERIAL sequences ahead of imported IDs to prevent the next INSERT
            # from colliding with a row copied from SQLite.
            for table in SERIAL_TABLES:
                target.execute(
                    "SELECT setval(pg_get_serial_sequence('" + table
                    + "', 'id'), COALESCE(MAX(id), 1), "
                    + "COALESCE(MAX(id) IS NOT NULL, FALSE)) FROM " + table
                )

            target.execute(
                "INSERT INTO qureo_meta_migrations(migration_key, applied_at) "
                "VALUES(?, ?) ON CONFLICT(migration_key) DO NOTHING",
                (migration_key, datetime.now(timezone.utc).isoformat()),
            )

        logger.info(
            "Legacy SQLite import completed for tables: %s",
            ", ".join(f"{name}={count}" for name, count in copied_rows.items()) or "none",
        )
        return {"status": "completed", "copied_rows": copied_rows}
    finally:
        source.close()
