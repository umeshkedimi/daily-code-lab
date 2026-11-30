import gc

import pytest

from solution import StrongNode, WeakNode, watch


@pytest.fixture
def gc_disabled():
    gc.disable()
    try:
        yield
    finally:
        gc.enable()


# --- basic correctness, independent of garbage collection ----------------


def test_strong_node_add_child_sets_both_directions():
    parent = StrongNode("parent")
    child = StrongNode("child")
    parent.add_child(child)
    assert child.parent is parent
    assert parent.children == [child]


def test_weak_node_add_child_sets_both_directions():
    parent = WeakNode("parent")
    child = WeakNode("child")
    parent.add_child(child)
    assert child.parent is parent
    assert parent.children == [child]


def test_weak_node_parent_is_none_when_never_set():
    node = WeakNode("solo")
    assert node.parent is None


# --- the headline claim: a strong cycle survives refcounting alone ------


def test_strong_cycle_survives_refcounting_alone_until_gc_collect(gc_disabled):
    log = []
    parent = StrongNode("parent")
    child = StrongNode("child")
    parent.add_child(child)
    watch(parent, "parent", log)
    watch(child, "child", log)

    del parent, child
    assert log == []  # neither freed by refcounting alone

    gc.collect()
    assert sorted(log) == ["child", "parent"]


# --- breaking the cycle: refcounting alone is sufficient -----------------


def test_weak_backreference_frees_both_immediately_no_gc_collect_needed():
    log = []
    parent = WeakNode("parent")
    child = WeakNode("child")
    parent.add_child(child)
    watch(parent, "parent", log)
    watch(child, "child", log)

    del parent, child
    assert sorted(log) == ["child", "parent"]  # freed immediately


def test_weak_backreference_parent_and_child_are_freed_independently():
    log = []
    parent = WeakNode("parent")
    child = WeakNode("child")
    parent.add_child(child)
    watch(parent, "parent", log)
    watch(child, "child", log)

    del parent  # child is still referenced locally here
    assert log == ["parent"]  # only parent freed so far

    del child
    assert sorted(log) == ["child", "parent"]


def test_weak_backreference_parent_property_returns_none_after_parent_freed():
    parent = WeakNode("parent")
    child = WeakNode("child")
    parent.add_child(child)

    del parent
    assert child.parent is None
