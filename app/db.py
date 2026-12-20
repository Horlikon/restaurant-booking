"""Подключение к SQLite, схема базы данных и транзакции."""
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS halls (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS tables (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    number    INTEGER NOT NULL UNIQUE CHECK (number > 0),
    capacity  INTEGER NOT NULL CHECK (capacity BETWEEN 1 AND 20),
    hall_id   INTEGER NOT NULL REFERENCES halls(id),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);
CREATE TABLE IF NOT EXISTS guests (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    phone     TEXT NOT NULL UNIQUE,
    email     TEXT,
    note      TEXT
);
CREATE TABLE IF NOT EXISTS employees (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    role      TEXT NOT NULL CHECK (role IN ('admin', 'host', 'waiter', 'manager')),
    login     TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS reservations (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    code         TEXT NOT NULL UNIQUE,
    guest_id     INTEGER NOT NULL REFERENCES guests(id),
    table_id     INTEGER NOT NULL REFERENCES tables(id),
    start_at     TEXT NOT NULL,
    duration_min INTEGER NOT NULL CHECK (duration_min > 0),
    party_size   INTEGER NOT NULL CHECK (party_size > 0),
    status       TEXT NOT NULL,
    comment      TEXT,
    created_by   INTEGER REFERENCES employees(id),
    created_at   TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS ix_res_table_start ON reservations(table_id, start_at);
CREATE TABLE IF NOT EXISTS status_history (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL REFERENCES reservations(id),
    old_status     TEXT,
    new_status     TEXT NOT NULL,
    changed_by     INTEGER REFERENCES employees(id),
    changed_at     TEXT NOT NULL
);
"""


def connect(path: str = ":memory:") -> sqlite3.Connection:
    """Открывает соединение, включает внешние ключи и создаёт схему."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection):
    """Атомарное выполнение группы операций: commit либо rollback."""
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
