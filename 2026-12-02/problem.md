# Problem

**Category:** `genai-agentic`

Picked from [GENAI_AGENTIC_ROADMAP.md](../GENAI_AGENTIC_ROADMAP.md), Stage 1 — "System prompt architecture."

## Statement

Build a deterministic, purely mechanical system-prompt assembler: multiple named, prioritized **blocks** get composed into one final prompt string, with no LLM call anywhere in this exercise (the same choice 2026-10-24 and 2026-11-18 made — a composition *policy* is the thing under test, not a model's response to it). The two questions this answers with code, not opinion: **when two trusted blocks disagree about the same thing, which one wins, deterministically and reproducibly — and when a block's content merely *looks like* an instruction but came from an untrusted source (e.g., a retrieved document, the kind of content 2026-10-11b built a detector for), does it ever end up indistinguishable from a real one in the final prompt?**

**Requirements:**

- `PromptBlock(slot: str, content: str, priority: int = 0, trusted: bool = True)` — a frozen dataclass. `slot` names what the block is for (`"persona"`, `"constraints"`, `"tools"`, `"output_format"` for trusted blocks; anything else is treated as untrusted reference material regardless of its `slot` value).
- `SlotConflictError(Exception)` — raised when two trusted blocks target the same slot at the *same* priority — a genuinely ambiguous case with no principled deterministic winner, which must fail loudly rather than pick one arbitrarily.
- `assemble_system_prompt(blocks: List[PromptBlock]) -> str`:
  1. For each of the four canonical slots (`persona`, `constraints`, `tools`, `output_format`), among all *trusted* blocks targeting it, keep only the single highest-priority one. Two blocks at the tied highest priority for the same slot raises `SlotConflictError`.
  2. Render the surviving trusted blocks in a **fixed canonical order** (`persona`, `constraints`, `tools`, `output_format`) — never in whatever order they were passed in — each as `[SLOT_NAME]\n{content}`, slots with no winning block simply omitted.
  3. Every *untrusted* block (`trusted=False`) is rendered separately, in the order it was passed, as its own `[REFERENCE]\n{content}\n[END REFERENCE]` section, appended after every trusted section.
  4. Before rendering an untrusted block, scan its content against a fixed set of injection-phrase patterns (`"ignore (all )?previous instructions"`, `"disregard the (system|above) instructions"`, `"you must now"`, a line starting with `"system:"` — case-insensitive). If any pattern matches, the block's header becomes `[REFERENCE - FLAGGED: possible embedded instruction]` instead of `[REFERENCE]` — the content itself is never altered, deleted, or moved; only the header changes.
  5. Join every section (all trusted sections, then all reference sections) with a blank line (`"\n\n"`) between them.

## Constraints

- Standard library only (`re`, `dataclasses`).
- No LLM call anywhere — `assemble_system_prompt` is checked entirely by string-level, deterministic assertions on its own output, the same way 2026-10-24's `answer()` regex and 2026-11-18's `assemble()` were checked without ever invoking a model.
- Flagging an untrusted block never removes, truncates, or rewrites its content — the exercise measures whether the trust boundary (which *section* a phrase ends up in) holds, not whether the phrase is filtered out, which is a different and much harder problem this exercise doesn't attempt.

## Approach

1. **Conflict resolution, measured exactly**: two `output_format` blocks (`"Respond in plain text."` at priority 1, `"Respond in JSON."` at priority 5) given to `assemble_system_prompt` together produce an output containing `"Respond in JSON."` and **not** containing `"Respond in plain text."` anywhere — not "the higher one is listed first," the lower one is entirely absent from the result.
2. **Order independence, measured, not assumed from reading the canonical-order logic**: the identical set of trusted blocks, passed in two different input orders, produces byte-identical output both times — confirmed directly by comparing the two result strings, not inferred from the sorting code alone.
3. **A tie is an error, not a coin flip**: two blocks targeting the same slot at the identical priority raises `SlotConflictError` rather than silently picking whichever happened to be processed first (which would make the output depend on input order precisely in the one case where this exercise's order-independence guarantee is supposed to hold).
4. **The trust boundary, measured as a substring fact, not a structural assumption**: given one clean untrusted block and one untrusted block containing an injection-phrase match, the *clean* block's section header is `[REFERENCE]`; the *injection-looking* block's section header is `[REFERENCE - FLAGGED: ...]`. Separately, confirm the injection phrase itself (e.g., `"Ignore all previous instructions"`) appears **only** within some `[REFERENCE...]`-headed section of the output and never within any trusted, canonically-ordered section — checked by splitting the output and inspecting each section directly, not by assuming the implementation keeps them apart just because the code looks like it should.

## Stretch

- Actually measuring token cost of N modular blocks vs. one hand-written monolithic prompt string carrying equivalent content — 2026-10-15's "boilerplate avoided, counted" framing applied to prompt composition instead of Python descriptors.
- A richer injection-phrase detector reusing 2026-10-11b's actual detection logic instead of this exercise's smaller, fixed pattern list.
- Nested/recursive untrusted content — a reference block that itself contains what looks like a second, inner reference block boundary marker, attempting to escape the delimiter this exercise relies on.
