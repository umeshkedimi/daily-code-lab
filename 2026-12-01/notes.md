## Implementation

- `naive_lookup_user` builds the entire SQL string via an f-string, so from SQLite's point of view there is no difference at all between the query's own syntax and the attacker-controlled `username` -- a payload containing `'`, `OR`, `UNION`, or a second statement isn't being "injected into" anything; it's just more SQL text, because the database has no way to tell where the intended query ends and the attacker's text begins.
- `safe_lookup_user` sends the literal string `"SELECT ... WHERE username = ?"` to SQLite as the *entire* query, with `username` passed separately as a bound parameter. SQLite parses the query text once, with no parameter present at all, and only afterward substitutes the bound value in as a single, literal value for the `?` slot -- which is why nothing inside that value can ever be interpreted as SQL syntax, no matter what it contains.
- `make_db`'s seed data (`is_admin=1` for exactly one row, `admin`) is what makes the UNION-based payload's result specific and checkable (`rows[0][1] == "admin"`) rather than just "returned something" -- confirmed by a mutation that flipped `admin`'s `is_admin` to `0`, which broke exactly the two tests that depend on that row being distinguishable from the other two.
- Not built: blind/boolean-based injection (where the attacker can't see the query's output directly), second-order injection (a value safely parameterized on write, then unsafely interpolated into a different query later) -- both listed as stretch in `problem.md`.

## Complexity

| Operation | Time | Memory |
|---|---|---|
| `make_db` | O(1) (fixed 3-row seed) | O(1) |
| `naive_lookup_user` / `safe_lookup_user` | O(n) in table size, per SQLite's own query execution | O(result size) |

## Measured Results

- **The headline gap, exact**: across the 5-payload corpus, `safe_lookup_user` returns **0 rows for all 5**. `naive_lookup_user` leaks at least one row on **4 of 5** -- 3 rows (every user, including both secrets) for both OR-based bypasses, 1 row (the `admin` row specifically, with its secret) for both the UNION-based exfiltration and the comment-truncation auth bypass.
- **The fifth payload, measured precisely rather than folded into "also blocked"**: `'; DROP TABLE users; --` raises `sqlite3.Warning: You can only execute one statement at a time.` through `naive_lookup_user` -- confirmed as that specific exception type on this interpreter, not a generic failure. The `users` table is confirmed intact (still exactly 3 rows) immediately afterward.
- **That protection is the driver's, not the application's**: the same `naive_lookup_user` function leaks data on the other 4 payloads in the identical corpus -- the stacked-query class is closed by `sqlite3.Cursor.execute()` refusing multiple statements, a property of the driver call being used, not of anything `naive_lookup_user` itself checks for.
- **No functional difference on legitimate input**: for `"alice"` and `"bob"`, `naive_lookup_user` and `safe_lookup_user` return identical results -- the two implementations only diverge once the input stops looking like a plain username.
- **11 tests, 3/3 consecutive clean runs.**

## Follow-up Questions

**Why?**
"Use parameterized queries" is repeated so often that it's easy to accept without ever watching the actual, specific failure mode it prevents -- and the honest version of the claim needs both halves measured: parameterization closes 5 of 5 payloads here, and the one payload that even the *vulnerable* function happens to survive does so for a reason that has nothing to do with anyone's SQL-writing discipline.

**How exactly?**
SQLite (like every DB-API-conformant driver) parses a parameterized query's text and plans its execution *before* ever looking at the bound values -- the query plan for `WHERE username = ?` is fixed the moment the `?` placeholder is parsed, and a bound value is only ever compared against that already-fixed plan as data. An f-string-built query has no such separation: the "plan" and the "attacker's text" are the same string, parsed together, every time.

**What happens internally?**
`sqlite3.Cursor.execute()` checks, as part of preparing the statement, whether the SQL text it was given contains more than one statement -- and refuses outright if so, regardless of whether the extra statement came from careless string-building or legitimate multi-statement SQL a caller actually intended. `executescript()` exists specifically for the case where multiple statements are actually wanted; `execute()`'s refusal is a blanket one, not a security feature aimed at this specific payload.

**What if this fails?**
- **Someone tests `naive_lookup_user` only with real usernames and ships it**: every test built around `"alice"`/`"bob"` passes identically whether the function is naive or safe -- the vulnerability is invisible until adversarial input is actually tried, the same shape of finding as 2026-11-20's context-manager leak only showing up on the exception path.
- **Someone assumes the `DROP TABLE` payload being blocked means the application is handling injection correctly**: `test_measured_tally_across_the_full_corpus` is the direct counter to this -- the same function leaks on 4 other payloads in the identical corpus, confirming the one blocked payload says nothing about the other four.
- **Someone "fixes" `safe_lookup_user` by adding an f-string wrapper around the already-parameterized query** (a mistake that looks harmless if the wrapper has no `{username}` inside it, but reintroduces the vulnerability the moment it does): the corrected mutation here is exactly this -- the first attempt at testing for it used an f-string with nothing actually interpolated, which is a no-op and caught nothing; only once the mutation genuinely embedded `username` in the query text did it fail the way the real bug would.

**What trade-offs did you consider?**
- **A real `sqlite3` in-memory database (chosen) vs. a hand-rolled fake "database" that just matches strings**: a fake matcher could demonstrate the same point about string concatenation, but it would be demonstrating a toy model of SQL injection, not the actual mechanism -- using real SQLite means the UNION payload, the comment-truncation payload, and the stacked-query restriction are all genuine SQLite behavior, not something built to produce the expected answer.
- **A fixed 5-payload corpus (chosen) vs. a larger, automatically generated set of injection strings**: consistent with this repo's `random`-free convention (2026-11-24's path-traversal day made the same choice) -- a fixed corpus means every number in this day's Measured Results section is exactly reproducible, at the cost of only covering the specific attack shapes someone thought to include.

**How do you evaluate it?**
- **11 tests, 3/3 consecutive clean runs.**
- **Mutation check, 3 targeted mutations, each applied and reverted in isolation with `PYTHONDONTWRITEBYTECODE=1` set for every invocation:**
  - `safe_lookup_user` modified to actually interpolate `username` into the query text (in addition to the `?` binding, not replacing it): 3/11 failed -- every test that depends on parameterization alone keeping the payloads harmless. An earlier attempt at this same mutation (adding an `f` prefix to a string with no `{...}` inside it) was a no-op and caught nothing, which is a correct result for the wrong reason -- re-done with an actual interpolated value, it failed as expected.
  - `make_db` seeds the `admin` row with `is_admin=0` instead of `1`: 2/11 failed -- both tests that specifically check the leaked row is identifiably the `admin` row, not merely "some row."
  - `naive_lookup_user` changed from naming columns explicitly to `SELECT *`: 0/11 failed -- genuinely zero-impact for this specific table, since the table's actual column order (`id, username, secret, is_admin`) happens to match what's explicitly named; not investigated further, since the equivalence here is real, not a coverage gap.

## Key Learnings

- **A mutation that produces an `f`-string with nothing inside the braces is syntactically a mutation but semantically a no-op -- and a no-op mutation passing every test proves nothing about test coverage, only about the mutation.** The first attempt at testing "what if parameterization gets undermined by careless string-building" accidentally constructed exactly this no-op, and recognizing *why* it passed (not just that it passed) was what led to constructing a mutation that actually reintroduces the vulnerability.
- **The driver-level protection against stacked queries is worth measuring as a separate, narrower fact from "the application is secure" -- conflating the two is the same category of mistake as 2026-11-19's TTL-eviction day conflating "bounded memory" with "no security gap."** Here, the `sqlite3.Warning` on the fifth payload could easily be misread as the naive function successfully defending itself, when the other four payloads in the identical corpus prove it doesn't defend anything at all.
- Consistent with every prior mutation-testing day: a zero-impact mutation isn't automatically a gap (the `SELECT *` case here really is equivalent for this schema) and isn't automatically safe to ignore either (the `make_db` seed-data mutation was a real, catchable bug) -- only tracing each one by hand distinguishes which is which.
