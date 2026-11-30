"""Reference cycles, weak references, and garbage collection --
measured with weakref.finalize as a deterministic "was this object
actually destroyed yet" signal, rather than assumed from how
refcounting and gc are supposed to work."""

from __future__ import annotations

import weakref
from typing import List, Optional


class StrongNode:
    def __init__(self, name: str) -> None:
        self.name = name
        self.parent: Optional["StrongNode"] = None
        self.children: List["StrongNode"] = []

    def add_child(self, child: "StrongNode") -> None:
        """Strong back-reference -- creates a reference cycle between
        self and child.
        """
        child.parent = self
        self.children.append(child)


class WeakNode:
    def __init__(self, name: str) -> None:
        self.name = name
        self._parent_ref: Optional["weakref.ref[WeakNode]"] = None
        self.children: List["WeakNode"] = []

    @property
    def parent(self) -> Optional["WeakNode"]:
        """Dereferences _parent_ref; None if there is no parent, or
        if the parent has already been freed.
        """
        if self._parent_ref is None:
            return None
        return self._parent_ref()

    def add_child(self, child: "WeakNode") -> None:
        """Weak back-reference -- no cycle between self and child."""
        child._parent_ref = weakref.ref(self)
        self.children.append(child)


def watch(obj, name: str, log: List[str]) -> "weakref.finalize":
    """Registers a finalizer that appends name to log the moment obj
    is actually destroyed.
    """
    return weakref.finalize(obj, log.append, name)
