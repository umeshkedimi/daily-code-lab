## Implementation

- `StrongNode.add_child` is the obvious, natural implementation of a tree back-reference -- `child.parent = self` plus `self.children.append(child)` -- and that's exactly the point: nothing about it looks wrong, and nothing about it is wrong in the sense of producing an incorrect tree. The cycle is a structural consequence of the design, not a coding mistake.
- `WeakNode.parent` guards `self._parent_ref is None` before calling it, because `_parent_ref` itself can be in two different "no parent" states that must be handled differently: never set (plain `None`, not callable) versus set but now dead (a live `weakref.ref` object that, when called, returns `None`). Calling a `None` directly rather than checking for it first raises `TypeError`, not the intended "no parent" result -- confirmed directly by a mutation that removed the guard.
- `watch`'s entire job is to register `weakref.finalize(obj, log.append, name)` without capturing `obj` itself anywhere `log.append` or the enclosing function can hold onto strongly. `weakref.finalize` is specifically designed to hold only a weak reference to its target -- confirmed by a mutation that deliberately captured `obj` in a closure passed as the callback, which immediately turned every "freed without `gc.collect()`" test into a failure, including the strong-cycle test, since the extra strong reference from the broken `watch()` is itself enough to keep the cycle's objects alive past where `gc.collect()` would otherwise free them.
- Not built: `__del__` interactions with the cycle (and PEP 442's pre-3.4 permanently-uncollectable case), `weakref.WeakValueDictionary`/`WeakSet` as container-level alternatives, `gc.get_referrers()`/`get_referents()` for inspecting the live cycle's structure -- all listed as stretch in `problem.md`.

## Complexity

| Operation | Time | Memory |
|---|---|---|
| `StrongNode.add_child` / `WeakNode.add_child` | O(1) | O(1) |
| `WeakNode.parent` | O(1) | O(1) |
| `watch` | O(1) | O(1) |

## Measured Results

- **The headline gap, exact**: a `StrongNode` parent/child pair, with every external reference dropped (`del parent, child`), produces an empty finalizer log immediately -- refcounting alone cannot free either object. Only after an explicit `gc.collect()` does the log show both names. The identical experiment with `WeakNode` shows both names in the log **immediately**, with `gc.collect()` never called anywhere in that test.
- **Independence, confirmed directly**: with `WeakNode`, deleting only the external reference to `parent` (while `child`'s local variable is still alive) frees `parent` alone -- the log shows exactly `["parent"]`, not both. `child` is freed only once its own last reference (the local variable) is also dropped.
- **The cost of the weak reference, measured, not left implicit**: once `parent` has been freed, `child.parent` returns `None` rather than raising or returning a stale object -- the one behavioral difference a caller of `WeakNode.parent` has to handle that a `StrongNode.parent` caller never does.
- **7 tests, 3/3 consecutive clean runs.**

## Follow-up Questions

**Why?**
"Reference cycles leak memory in Python" and "weak references fix it" are both things people repeat without necessarily having watched either one actually happen -- `weakref.finalize` turns "has this object been destroyed" from an inference about CPython internals into a fact observable from ordinary Python code, which is what makes both halves of the claim falsifiable instead of folklore.

**How exactly?**
CPython frees an object via plain refcounting the instant its reference count hits zero -- no exceptions, no delay. A reference cycle can never reach a refcount of zero through normal deletion, because each object's own refcount accounting is correct (it genuinely is still referenced -- by the other object in the cycle) even after every external reference is gone. The generational cyclic garbage collector exists specifically to find these in-memory-but-refcount-nonzero cycles and free them anyway, which is why `gc.collect()` -- not more deletion -- is what's needed to close the gap.

**What happens internally?**
`weakref.ref(self)` creates an object that tracks `self` without incrementing its refcount at all. Calling it (`self._parent_ref()`) returns the live object if it still exists, or `None` once CPython has actually deallocated it -- the weak reference itself survives its referent's death and simply starts reporting `None`, rather than becoming invalid or raising. `weakref.finalize` builds on the same underlying mechanism: it's notified when its target is actually collected and runs its callback exactly once, after which it detaches itself.

**What if this fails?**
- **Someone assumes `.parent` always returns a live object because it did a moment ago**: `test_weak_backreference_parent_property_returns_none_after_parent_freed` is the concrete version of exactly this assumption breaking, and it's a guard every caller of a weak-reference-backed property has to write, which `StrongNode.parent` never requires.
- **Someone "adds caching" to `watch` or a similar helper by stashing the watched object in a side list "just in case"**: the corrected mutation here is exactly this mistake, and it silently defeats the entire point -- not just of the helper, but of every test built on top of it, since the accidental strong reference keeps even the already-broken-cycle case alive past where `gc.collect()` should have freed it.
- **Someone assumes a reference cycle is a permanent leak, full stop**: `test_strong_cycle_survives_refcounting_alone_until_gc_collect`'s second half is the falsifiable correction -- it's not permanent, it's contingent on `gc.collect()` (automatic or manual) actually running, which is a different, more precise claim than "leaked forever."

**What trade-offs did you consider?**
- **`gc.disable()` + `finally: gc.enable()` around the one test that needs to observe "not yet collected" (chosen) vs. trusting that the automatic collector simply won't run during a two-line test**: CPython's generational collector triggers based on allocation-count thresholds, not a schedule a test can reason about -- leaving it enabled would make the "before `gc.collect()`" half of the headline test pass or fail depending on unrelated allocations elsewhere in the same test run, which is exactly the kind of flakiness this repo's house style exists to avoid.
- **A pytest fixture (`gc_disabled`) for the enable/disable pairing (chosen) vs. a bare `try`/`finally` inside the one test that needs it**: only one test currently needs this, so either would have worked for today's scope -- the fixture was chosen anyway because it makes the re-enable guarantee independent of whichever test body is written inside it, in case a second GC-sensitive test gets added later.

**How do you evaluate it?**
- **7 tests, 3/3 consecutive clean runs.**
- **Mutation check, 3 targeted mutations, each applied and reverted in isolation with `PYTHONDONTWRITEBYTECODE=1` set for every invocation:**
  - `WeakNode.add_child` stores a strong callable (`lambda: self`) instead of `weakref.ref(self)`, reintroducing the cycle under a different disguise: 3/7 failed -- every test that depends on the weak reference actually being weak.
  - `WeakNode.parent` removes the `self._parent_ref is None` guard, calling it unconditionally: 1/7 failed with a `TypeError` rather than a wrong boolean -- the "never set" case crashes outright, while the "set but dead" case (a real `weakref.ref` returning `None`) would have worked fine even without the guard, so only the specific test for the never-set case caught it.
  - `watch`'s callback closure captures `obj` directly (an accidental strong reference), rather than relying solely on `weakref.finalize`'s own weak tracking: 3/7 failed, including the strong-cycle test -- the extra strong reference the broken `watch()` introduces is, by itself, enough to keep objects alive past where `gc.collect()` should free them, which is a strong argument for why `watch()`'s own correctness matters just as much as `WeakNode`'s.

## Key Learnings

- **A reference cycle is not a bug in the code that creates it -- `StrongNode.add_child` is the textbook-correct way to wire up a two-way tree link, and the cycle is an unavoidable structural consequence, not a mistake to "fix" in that function.** The actual design decision is whether the *back*-reference specifically needs to be strong at all, which `WeakNode` answers by making only the direction that doesn't need to keep anything alive (child-to-parent) weak, while the direction that legitimately owns its targets (parent-to-children) stays strong.
- **The measurement tool (`watch`) has to be at least as carefully correct as the thing it's measuring, or the measurement silently lies.** The corrected third mutation is the sharpest version of this: a bug in `watch()` alone (not in either `Node` class) was enough to make even the *already-broken* strong-cycle test's second assertion fail too, because the tool itself introduced a second, independent reason for the cycle to survive. This is the same lesson as 2026-11-24's `escapes_base` needing to resolve paths the same way `safe_join` does -- a measurement that takes a shortcut the real mechanism doesn't take isn't measuring the real mechanism.
- Consistent with every prior mutation-testing day: a mutation that fails for the *wrong* reason (a crash instead of a clean assertion failure, as with the missing-`None`-guard case) is still a caught bug, but it's worth noticing *which* of two similar-looking "no parent" states it actually exercised -- the never-set case and the parent-died case are genuinely different code paths that happened to collapse into the same guard, and only one of the two needed the guard to avoid crashing outright.
