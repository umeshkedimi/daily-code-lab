"""System prompt architecture: deterministic composition of
prioritized blocks, with a measured trust boundary between trusted
instruction blocks and untrusted reference content -- no LLM call
anywhere, the same choice 2026-10-24 and 2026-11-18 made."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

CANONICAL_SLOT_ORDER = ["persona", "constraints", "tools", "output_format"]

INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in [
        r"ignore (all )?previous instructions",
        r"disregard the (system|above) instructions",
        r"you must now",
        r"^system:",
    ]
]


class SlotConflictError(Exception):
    pass


@dataclass(frozen=True)
class PromptBlock:
    slot: str
    content: str
    priority: int = 0
    trusted: bool = True


def assemble_system_prompt(blocks: List[PromptBlock]) -> str:
    """Resolves trusted-slot conflicts by priority (ties raise
    SlotConflictError), renders trusted slots in CANONICAL_SLOT_ORDER,
    then renders untrusted blocks as flagged/unflagged reference
    sections in input order.
    """
    trusted_by_slot = {}
    for block in blocks:
        if not block.trusted or block.slot not in CANONICAL_SLOT_ORDER:
            continue
        existing = trusted_by_slot.get(block.slot)
        if existing is None or block.priority > existing.priority:
            trusted_by_slot[block.slot] = block
        elif block.priority == existing.priority and block is not existing:
            raise SlotConflictError(
                f"slot {block.slot!r} has two blocks at equal priority {block.priority}"
            )

    trusted_sections = []
    for slot in CANONICAL_SLOT_ORDER:
        winner = trusted_by_slot.get(slot)
        if winner is not None:
            trusted_sections.append(f"[{slot.upper()}]\n{winner.content}")

    reference_sections = []
    for block in blocks:
        if block.trusted:
            continue
        flagged = any(pattern.search(block.content) for pattern in INJECTION_PATTERNS)
        header = (
            "[REFERENCE - FLAGGED: possible embedded instruction]" if flagged else "[REFERENCE]"
        )
        reference_sections.append(f"{header}\n{block.content}\n[END REFERENCE]")

    return "\n\n".join(trusted_sections + reference_sections)
