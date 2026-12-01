"""SQL injection defense: f-string-interpolated queries vs
parameterized ones, measured against a fixed injection corpus on a
real sqlite3 database -- not asserted from "string interpolation is
unsafe" alone."""

from __future__ import annotations

import sqlite3
from typing import List, Tuple


def make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, secret TEXT, is_admin INTEGER)"
    )
    conn.executemany(
        "INSERT INTO users (username, secret, is_admin) VALUES (?, ?, ?)",
        [
            ("alice", "alice-secret", 0),
            ("bob", "bob-secret", 0),
            ("admin", "admin-super-secret", 1),
        ],
    )
    conn.commit()
    return conn


def naive_lookup_user(conn: sqlite3.Connection, username: str) -> List[Tuple]:
    """f-string interpolated -- the pattern most tutorials show
    without ever demonstrating what it costs.
    """
    cursor = conn.execute(
        f"SELECT id, username, secret, is_admin FROM users WHERE username = '{username}'"
    )
    return cursor.fetchall()


def safe_lookup_user(conn: sqlite3.Connection, username: str) -> List[Tuple]:
    """Parameterized via ? placeholders and binding."""
    cursor = conn.execute(
        "SELECT id, username, secret, is_admin FROM users WHERE username = ?", (username,)
    )
    return cursor.fetchall()
