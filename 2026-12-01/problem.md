# Problem

**Category:** `security`

## Statement

Implement the same user-lookup query two ways against a real `sqlite3` database — one built with an f-string (the pattern most SQL tutorials demonstrate without ever showing what it costs), one with `?` placeholders and parameter binding — and measure, against a fixed corpus of classic injection payloads, exactly how many rows each one leaks. Not "string interpolation is unsafe" — a specific count, against a specific corpus, on a real database.

**Requirements:**

- `make_db() -> sqlite3.Connection` — an in-memory database with one `users` table (`id`, `username`, `secret`, `is_admin`), seeded with exactly three rows: `alice` (`is_admin=0`), `bob` (`is_admin=0`), `admin` (`is_admin=1`). Fresh on every call, for test isolation.
- `naive_lookup_user(conn: sqlite3.Connection, username: str) -> List[Tuple]` — `conn.execute(f"SELECT id, username, secret, is_admin FROM users WHERE username = '{username}'")`, fetched and returned as a list of rows.
- `safe_lookup_user(conn: sqlite3.Connection, username: str) -> List[Tuple]` — the same query, `conn.execute("SELECT id, username, secret, is_admin FROM users WHERE username = ?", (username,))`.

## Constraints

- Standard library only (`sqlite3`).
- Every test that calls `naive_lookup_user` with a payload that *might* raise (see Approach, item 3) must handle the specific exception type actually raised by this interpreter's `sqlite3` module, confirmed directly rather than assumed from a generic `except Exception`.

## Approach

1. **The measured headline, against a fixed 5-payload corpus** (`alice' OR '1'='1`, `nonexistent' OR 1=1 --`, a UNION-based exfiltration attempt targeting `is_admin=1` rows, `'; DROP TABLE users; --`, and the comment-truncation auth-bypass `admin'--`): `safe_lookup_user` returns **zero rows for every single payload** — parameter binding means the entire payload string is just a username that doesn't exist, no matter what SQL-looking characters it contains. `naive_lookup_user` leaks at least one row (someone else's `secret`, or the `admin` row specifically) on **4 of the 5** payloads.
2. **The fifth payload is the interesting one, measured precisely rather than lumped in with "also blocked"**: `'; DROP TABLE users; --` doesn't leak any rows through `naive_lookup_user` — it raises an exception instead, because Python's `sqlite3.Cursor.execute()` refuses to run more than one SQL statement per call, full stop. This has to be confirmed as a specific, named exception type on the interpreter actually running this suite (the same discipline 2026-10-15 used for `AttributeError` wording), not assumed to be some generic error.
3. **That protection belongs to the driver, not the application — measured, not just asserted**: after the failed `DROP TABLE` attempt via `naive_lookup_user`, the `users` table still exists and still has exactly 3 rows, confirmed by a direct follow-up query — but this is `sqlite3.Cursor.execute()`'s own single-statement restriction doing the protecting, not anything `naive_lookup_user` itself does. The other 4 payloads in the same corpus prove the application-level code is still fully vulnerable; the stacked-query class merely happens to be closed by something else entirely.
4. **No functional difference on legitimate input**: for `"alice"` and `"bob"` (real usernames, nothing adversarial), `naive_lookup_user` and `safe_lookup_user` return the identical single row — the two implementations only diverge once the input stops looking like a plain username, the same shape of finding as 2026-11-19's naive/secure signature comparators agreeing on every functional outcome and differing only in what adversarial input can do to them.

## Stretch

- `sqlite3.Cursor.execute()`'s single-statement restriction is `sqlite3`-specific; many other DB-API drivers (and some ORMs' raw-SQL escape hatches) permit stacked queries through a single call — this exercise's finding about the `DROP TABLE` payload does not generalize to every SQL backend, and isn't claimed to.
- A second injection class this exercise doesn't cover: blind/boolean-based injection, where the attacker never sees the query's output directly and has to infer true/false from side channels (response time, error presence) — a different measurement problem than counting leaked rows directly.
- Second-order injection: a value that's safely parameterized on write, then later read back and unsafely interpolated into a *different* query — the vulnerability this exercise's `safe_lookup_user` alone doesn't fully rule out across an entire codebase.
