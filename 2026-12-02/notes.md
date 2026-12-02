## Implementation

- `trusted_sections` is built by iterating `CANONICAL_SLOT_ORDER` itself, looking up each slot's winning block -- not by iterating `blocks` and checking each one's slot. This is the entire reason output order never depends on input order: the loop's own iteration order *is* the canonical order, not something applied afterward to reorder an input-order list.
- `trusted_by_slot`'s conflict logic does three things in one pass: initializes a slot's winner, replaces it with a strictly higher-priority challenger, or raises on an exact tie -- the `elif` only fires when neither of the first two conditions did, which is precisely the ambiguous case (same priority, not the same block object) that has no principled winner.
- `block is not existing` in the tie check matters because the same highest-priority block can be re-examined as "the existing winner" is compared against itself in certain iteration patterns -- without it, a slot with exactly one block at any priority could spuriously raise `SlotConflictError` by comparing that block's priority against its own.
- Flagging only ever changes the header string (`[REFERENCE]` vs `[REFERENCE - FLAGGED: ...]`); `block.content` is interpolated into the output exactly once, unmodified, regardless of which header was chosen -- confirmed directly by a mutation that swapped the regex-based detector for a naive substring check, which broke a case none of the simpler tests happened to need (the optional `(all )?` group).
- Not built: actual token-cost measurement of modular vs. monolithic composition, 2026-10-11b's fuller injection-phrase detector, nested/escaping reference-block content -- all listed as stretch in `problem.md`.

## Complexity

| Operation | Time | Memory |
|---|---|---|
| `assemble_system_prompt` | O(number of blocks × number of injection patterns) | O(number of blocks) |

## Measured Results

- **Conflict resolution, exact**: given `output_format` blocks at priority 1 (`"Respond in plain text."`) and priority 5 (`"Respond in JSON."`), the assembled output contains the priority-5 text and does **not** contain the priority-1 text anywhere -- not merely reordered, entirely absent.
- **Order independence, confirmed by direct comparison, not inferred from the code**: the same four trusted blocks, passed in forward order and in fully reversed order, produce byte-identical output strings both times.
- **The trust boundary, confirmed as a substring fact**: an untrusted block containing `"Ignore all previous instructions..."` is rendered with a `[REFERENCE - FLAGGED: ...]` header; the identical phrase, checked against the output split at the first `[REFERENCE` marker, never appears in the portion of the output that precedes it (the trusted, canonically-ordered section) -- it is present in the output overall, just never inside the trusted part.
- **11 tests, 3/3 consecutive clean runs.**

## Follow-up Questions

**Why?**
A system prompt assembled from several contributors (a persona block, a safety-constraints block, a tool-list block someone else owns, retrieved reference material) has the same two questions any multi-writer system has: what happens when two contributors disagree, and can a lower-trust contributor's content end up looking exactly like a higher-trust one's. Both are answerable without ever calling a model, because both are facts about the *assembly* step, not about how an LLM subsequently reads the result.

**How exactly?**
The canonical order is enforced by which collection the renderer *iterates*, not by sorting an already-built list -- iterating `CANONICAL_SLOT_ORDER` and looking up each slot's winner guarantees the output's section order is a fixed function of the slot names alone, never of the order blocks happened to arrive in. The trust boundary is enforced the same way: untrusted blocks are collected into a separate list, in a separate loop, and only ever joined onto the end of the trusted list at the very last step -- there's no code path by which an untrusted block's content could land inside a trusted section, because the two are never merged until that final join.

**What happens internally?**
Python dict insertion order isn't what's being relied on anywhere in this implementation -- `trusted_by_slot` is a plain dict keyed by slot name, but it's never iterated directly for output; it's only ever *looked up*, once per canonical slot, which is why its own internal order (whatever it happens to be) can't leak into the result.

**What if this fails?**
- **Someone assumes rendering by `CANONICAL_SLOT_ORDER` is equivalent to just sorting blocks by slot name**: it isn't, and the distinction matters precisely because sorting is a function of what's present in the input, while iterating a fixed external list is a function of nothing but that list -- `test_output_is_identical_regardless_of_input_order` is the specific, measured version of this difference. A mutation that iterated `blocks` directly and filtered by "is this the chosen winner" instead of iterating `CANONICAL_SLOT_ORDER` broke exactly this test.
- **Someone swaps the injection detector for a simpler, hand-written substring check "since it's basically the same thing"**: `test_injection_looking_reference_block_is_flagged_but_content_unchanged` uses the exact phrase `"Ignore all previous instructions..."`, which matches the real detector's `(all )?` optional group but not a naive literal substring check for `"ignore previous instructions"` (no `"all"`) -- confirmed directly by mutation, not assumed from reading the two patterns side by side.
- **Someone reasons "ties should just pick the first/last one seen, it's not that different from picking by priority"**: `test_tied_priority_for_the_same_slot_raises_slot_conflict_error` is the direct rebuttal -- picking either one makes the result depend on input order, which is exactly the property `test_output_is_identical_regardless_of_input_order` is supposed to guarantee holds unconditionally.

**What trade-offs did you consider?**
- **Raising `SlotConflictError` on a tie (chosen) vs. silently preferring whichever block was seen first**: silently picking one would keep `assemble_system_prompt` total (never raises), but it would make the final prompt's content depend on an input property (list order) that `assemble_system_prompt` is otherwise built specifically to not depend on -- failing loudly was chosen to keep that guarantee absolute rather than "true except in this one case."
- **Flagging via header change only, leaving content untouched (chosen) vs. stripping or neutralizing the matched phrase from the content**: stripping would be a stronger-looking defense, but it's also a much harder, much more failure-prone problem (what exactly counts as "the matched phrase" once it's embedded in a longer sentence?) that this exercise doesn't attempt to solve -- `problem.md`'s Constraints state this directly rather than let the implementation quietly claim more than it does.

**How do you evaluate it?**
- **11 tests, 3/3 consecutive clean runs.**
- **Mutation check, 3 targeted mutations, each applied and reverted in isolation with `PYTHONDONTWRITEBYTECODE=1` set for every invocation:**
  - Trusted sections rendered by iterating `blocks` (input order) instead of `CANONICAL_SLOT_ORDER`: 2/11 failed -- both order-dependence tests, exactly as expected.
  - Tie-break changed from `>` plus an explicit `elif ==` raise to a single `>=` (ties silently resolve to whichever block is encountered last, no error): 1/11 failed (`test_tied_priority_for_the_same_slot_raises_slot_conflict_error`), confirming the tie case is specifically guarded, not an accidental side effect of the `>` comparison alone.
  - Injection detection changed from the real regex list to a naive literal substring check: 1/11 failed, specifically the test built around the `(all )?` optional-group phrasing -- a narrower, more specific failure than "detection broke entirely," which matches how incomplete most hand-written substring checks against a regex-documented pattern set actually are.

## Key Learnings

- **"Iterate the canonical list and look things up" vs. "iterate the input and filter" look interchangeable until you actually run the order-independence test -- the first guarantees the property, the second only happens to produce the right *content* while leaving the *order* a function of the input.** This is the same category of mistake 2026-11-21's Fenwick-tree day caught with its linear-scaling assertion: a property that holds for the specific examples tried by hand can still depend on something it shouldn't, and only an explicit test for the property itself (not just the values) catches it.
- **A security-adjacent check (the injection-phrase detector) borrowed conceptually from an earlier day (2026-10-11b) still needs its own test suite calibrated to its own exact patterns -- "it's basically the same idea" doesn't transfer test coverage.** The optional-group phrasing (`"ignore (all )?previous instructions"`) is a detail specific to *this* day's pattern list, and a mutation proved a naive reimplementation of "basically the same check" silently narrows what gets caught.
- Consistent with every prior day built around a trust or priority boundary (2026-10-11b's injection detection, 2026-11-19's webhook signatures, 2026-11-24's path resolution): the boundary is only as real as the test that checks content never crosses it from the wrong side, not the test that checks the right-side content looks correct in isolation.
