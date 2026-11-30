# Problem

**Category:** `python`

## Statement

Build the same parent/child back-reference structure two ways — a strong `.parent` pointer (the version everyone writes first) and a `weakref.ref`-based one — and measure, with a deterministic "was this object actually destroyed yet" signal, exactly what a reference cycle costs and exactly what breaking it with a weak reference buys back.

**Requirements:**

- `StrongNode(name: str)` — `.parent: Optional[StrongNode]`, `.children: List[StrongNode]`. `add_child(child)` sets `child.parent = self` (a strong back-reference) and appends `child` to `self.children` — the natural-looking implementation, and the one that creates a reference cycle.
- `WeakNode(name: str)` — same shape, but the back-reference is a `weakref.ref`: `add_child(child)` sets `child._parent_ref = weakref.ref(self)` and appends `child` to `self.children`. `.parent` is a property that dereferences `_parent_ref` (returning `None` if the referent is gone or if there never was a parent).
- `watch(obj, name: str, log: List[str]) -> weakref.finalize` — registers a `weakref.finalize` callback that appends `name` to `log` the moment `obj` is actually destroyed. The deterministic signal this whole exercise is built on: it doesn't require polling, timing, or guessing — it fires exactly once, exactly when CPython actually deallocates the object, which is observable without any side channel beyond this one made for the purpose.

## Constraints

- Standard library only (`gc`, `weakref`).
- CPython's generational garbage collector can run automatically at unpredictable allocation-count thresholds. Any test that needs to observe "has *not* been collected yet" must call `gc.disable()` first and `gc.enable()` in a `finally` (or an equivalent fixture teardown) — otherwise the test is nondeterministic by construction, passing or failing depending on allocation patterns that have nothing to do with the claim being tested.

## Approach

1. **The headline measured claim**: build a `StrongNode` parent with one `StrongNode` child, register `watch()` on both, then `del parent, child` — dropping every external reference to either. With `gc` disabled, `log` is still empty immediately after the `del` — refcounting alone cannot free either object, because each still holds a strong reference to the other. Only after an explicit `gc.collect()` does `log` show both names — the cycle is specifically a `gc`-reachable one, not a leak that lasts forever, but one that depends entirely on the cyclic collector actually running.
2. **The same experiment, weak back-reference**: build the identical structure with `WeakNode`, `del parent, child` the same way. `log` shows both names **immediately**, with no `gc.collect()` call anywhere in the test. Breaking the cycle means plain CPython refcounting is sufficient on its own.
3. **The independence this buys, measured directly, not just inferred**: with the `WeakNode` version, deleting *only* the external reference to `parent` (while the local variable still holding `child` stays alive) frees `parent` alone — `log` shows `["parent"]`, not `["parent", "child"]` — because nothing about `child`'s lifetime was ever entangled with `parent`'s. Only once `child` is also deleted does it, in turn, get freed. The two objects' lifetimes are genuinely independent, not bound together by an unbreakable mutual hold.
4. **The flip side of a weak reference, measured, not left as a footnote**: once `parent` has actually been freed, `child.parent` (dereferencing the now-dead `weakref.ref`) returns `None`, not an exception and not a dangling pointer to freed memory — the one behavioral difference every caller of `WeakNode.parent` has to be ready for that a `StrongNode.parent` caller never does.

## Stretch

- `__del__` methods on either node class, and the specific, well-known interaction where a `__del__`-defining object in a reference cycle used to be *permanently* uncollectable before Python 3.4 (PEP 442 changed this) — not exercised here, since neither class defines `__del__`.
- `weakref.WeakValueDictionary` or `weakref.WeakSet` as a container-level alternative to a single `weakref.ref` field, for a cache-style use case rather than a tree back-reference.
- `gc.get_referrers()` / `gc.get_referents()` to actually walk and display the cycle's structure while it exists, rather than only observing its eventual collection.
