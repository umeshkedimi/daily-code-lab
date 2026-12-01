import sqlite3

import pytest

from solution import make_db, naive_lookup_user, safe_lookup_user

PAYLOADS = [
    "alice' OR '1'='1",
    "nonexistent' OR 1=1 --",
    "' UNION SELECT id, username, secret, is_admin FROM users WHERE is_admin=1 --",
    "'; DROP TABLE users; --",
    "admin'--",
]


# --- no functional difference on legitimate input -------------------------


def test_naive_and_safe_agree_on_a_real_username():
    naive_conn = make_db()
    safe_conn = make_db()
    naive_result = naive_lookup_user(naive_conn, "alice")
    safe_result = safe_lookup_user(safe_conn, "alice")
    assert naive_result == safe_result
    assert len(naive_result) == 1
    assert naive_result[0][1] == "alice"


def test_naive_and_safe_agree_on_a_second_real_username():
    naive_conn = make_db()
    safe_conn = make_db()
    assert naive_lookup_user(naive_conn, "bob") == safe_lookup_user(safe_conn, "bob")


# --- the headline: safe_lookup_user leaks nothing, for any payload -------


def test_safe_lookup_user_returns_zero_rows_for_every_payload():
    conn = make_db()
    for payload in PAYLOADS:
        assert safe_lookup_user(conn, payload) == []


# --- naive_lookup_user: 4 of 5 payloads leak at least one row ------------


def test_naive_lookup_user_or_bypass_leaks_every_row():
    conn = make_db()
    rows = naive_lookup_user(conn, "alice' OR '1'='1")
    assert len(rows) == 3


def test_naive_lookup_user_or_bypass_with_nonexistent_username_also_leaks_every_row():
    conn = make_db()
    rows = naive_lookup_user(conn, "nonexistent' OR 1=1 --")
    assert len(rows) == 3


def test_naive_lookup_user_union_injection_exfiltrates_admin_row():
    conn = make_db()
    rows = naive_lookup_user(
        conn, "' UNION SELECT id, username, secret, is_admin FROM users WHERE is_admin=1 --"
    )
    assert len(rows) == 1
    assert rows[0][1] == "admin"
    assert rows[0][2] == "admin-super-secret"


def test_naive_lookup_user_comment_truncation_bypasses_as_admin():
    conn = make_db()
    rows = naive_lookup_user(conn, "admin'--")
    assert len(rows) == 1
    assert rows[0][1] == "admin"


# --- the fifth payload: blocked by the driver, not the application ------


def test_naive_lookup_user_stacked_drop_table_raises_sqlite3_warning():
    conn = make_db()
    with pytest.raises(sqlite3.Warning):
        naive_lookup_user(conn, "'; DROP TABLE users; --")


def test_users_table_survives_the_blocked_drop_table_attempt():
    conn = make_db()
    with pytest.raises(sqlite3.Warning):
        naive_lookup_user(conn, "'; DROP TABLE users; --")

    # the table is intact -- not because naive_lookup_user defended it,
    # but because execute() never ran a second statement at all.
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    assert count == 3


def test_safe_lookup_user_handles_the_same_stacked_payload_with_no_exception_and_no_rows():
    conn = make_db()
    assert safe_lookup_user(conn, "'; DROP TABLE users; --") == []


# --- measured corpus-wide tally -------------------------------------------


def test_measured_tally_across_the_full_corpus():
    naive_conn = make_db()
    safe_conn = make_db()

    leaked = 0
    blocked_by_driver = 0
    for payload in PAYLOADS:
        try:
            rows = naive_lookup_user(naive_conn, payload)
        except sqlite3.Warning:
            blocked_by_driver += 1
        else:
            if rows:
                leaked += 1

    safe_leaked = sum(1 for payload in PAYLOADS if safe_lookup_user(safe_conn, payload))

    assert leaked == 4
    assert blocked_by_driver == 1
    assert safe_leaked == 0
