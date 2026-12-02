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
    raise NotImplementedError
