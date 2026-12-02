# Daily Code Lab

A daily engineering practice repository. One coding problem, solved and documented, every day — building depth in Python, backend engineering, data structures & algorithms, system design, and GenAI / Agentic AI engineering for high-level software and AI engineering interviews.

## The Rule

**One problem per day, solved properly. No exceptions, no skipped days without a logged reason.**

- Depth over volume — some problems take longer than others; take the time needed to actually understand the problem and solution rather than rushing to close it out.
- Consistency compounds. One well-understood problem a day, done daily, produces a large and well-reasoned body of work over months.
- If a day is missed, it is logged in the [progress tracker](#progress-tracker), not silently skipped.

## Learning Goals

- Build fluency in Python idioms, standard library, and performance-aware code.
- Develop pattern recognition across core DSA problem classes (arrays, graphs, DP, trees, etc.).
- Practice backend engineering fundamentals: APIs, concurrency, data modeling, distributed systems basics.
- Build system design judgment through recurring design exercises and trade-off analysis.
- Apply GenAI/Agentic AI engineering concepts: LLM tool use, agent architectures, RAG, evaluation.
- Produce a durable, searchable reference of solved problems with reasoning, not just code.

## Problem Categories

| Category | Focus |
|---|---|
| `dsa` | Arrays, strings, trees, graphs, DP, greedy, heaps, backtracking |
| `python` | Language internals, idioms, standard library, performance |
| `backend` | APIs, databases, concurrency, caching, messaging, auth |
| `system-design` | Scalability, distributed systems, trade-off write-ups |
| `genai-agentic` | LLM tool use, agent design, RAG, prompt/context engineering, evals |
| `security` | Secure-by-design components: input validation, SSRF/injection defenses, threat modeling |

## Repository Structure

Organized by day, with each day containing one solved problem.

```
daily-code-lab/
├── README.md
├── 2026-08-12/
│   ├── problem.md
│   ├── solution.py
│   └── notes.md
├── 2026-08-13/
│   ├── problem.md
│   ├── solution.py
│   └── notes.md
└── ...
```

- Day folders are named `YYYY-MM-DD`.
- `problem.md` and `notes.md` together follow the [problem format](#problem-format) below.
- Solutions are written in the language most relevant to the category (Python by default, unless the problem specifically calls for another stack).

## Problem Format

Every problem is documented consistently across two files:

**`problem.md`**
1. **Problem** — statement, constraints, and category tag.
2. **Approach** — reasoning before code: brute force, then optimization path.

**`notes.md`**
3. **Implementation** — key design decisions, edge cases handled.
4. **Complexity** — time and space complexity, with justification.
5. **Follow-up Questions** — variations, scaling considerations, interview-style extensions.
6. **Key Learnings** — what was new, what was reinforced, mistakes made and corrected.

This format is non-negotiable — it's what turns solved problems into a reusable reference instead of a pile of scripts.

## GenAI / Agentic Roadmap

Staged topic checklist for the `genai-agentic` category, kept separately from
the tracker below: see [GENAI_AGENTIC_ROADMAP.md](GENAI_AGENTIC_ROADMAP.md).

## Progress Tracker

| Date | Problem | Category | Status |
|---|---|---|---|
| 2026-08-12 | [Bird class + external REST API](2026-08-12/problem.md) | `backend` | done |
| 2026-08-13 | [Redis-backed distributed rate limiter](2026-08-13/problem.md) | `backend` / `system-design` | done |
| 2026-08-14 | [Async concurrent multi-API fetch + combine](2026-08-14/problem.md) | `backend` | done |
| 2026-09-08 | [Redis-backed distributed lock](2026-09-08/problem.md) | `backend` / `system-design` | done |
| 2026-09-09 | [Async retry with exponential backoff + jitter](2026-09-09/problem.md) | `backend` | done |
| 2026-09-10 | [Async Postgres connection pool](2026-09-10/problem.md) | `backend` / `system-design` | done |
| 2026-09-11 | [FastAPI + LangChain OpenAI gateway, Docker, Terraform](2026-09-11/problem.md) | `genai-agentic` / `backend` | done |
| 2026-09-16 | [Tool-calling agent loop from scratch](2026-09-16/problem.md) | `genai-agentic` | done |
| 2026-09-17 | [LiteLLM-style unified LLM gateway](2026-09-17/problem.md) | `genai-agentic` / `backend` / `system-design` | done |
| 2026-09-17 (2nd) | [Rolling conversation-history summarizer](2026-09-17b/problem.md) | `genai-agentic` | done (exception to the 1/day rule) |
| 2026-09-20 | [LRU cache with O(1) ops, TTL, and thread safety](2026-09-20/problem.md) | `dsa` / `python` | done |
| 2026-09-21 | [SSRF-safe URL fetcher](2026-09-21/problem.md) | `security` / `backend` | done |
| 2026-09-24 | [Consistent hashing ring with virtual nodes](2026-09-24/problem.md) | `dsa` / `system-design` | done |
| 2026-09-26 | [RAG retrieval pipeline + evaluation harness](2026-09-26/problem.md) | `genai-agentic` | done |
| 2026-09-27 | [Union-Find (DSU) + Kruskal's MST](2026-09-27/problem.md) | `dsa` | done |
| 2026-09-28 | [Bloom filter, measured against its formulas](2026-09-28/problem.md) | `dsa` / `backend` | done |
| 2026-09-29 | [Binary min-heap + k-way merge](2026-09-29/problem.md) | `dsa` | done |
| 2026-09-29 (2nd) | [Trie (prefix tree) with pruning delete](2026-09-29b/problem.md) | `dsa` | done (exception to the 1/day rule) |
| 2026-09-30 | [Sliding window maximum (monotonic deque)](2026-09-30/problem.md) | `dsa` | done |
| 2026-09-30 (2nd) | [Topological sort (Kahn's + DFS), cross-checked](2026-09-30b/problem.md) | `dsa` | done (exception to the 1/day rule) |
| 2026-10-08 | [Rate limiter algorithm comparison (fixed/sliding/token bucket)](2026-10-08/problem.md) | `backend` / `system-design` | done |
| 2026-10-08 (2nd) | [JWT auth with refresh-token rotation + replay detection](2026-10-08b/problem.md) | `security` / `backend` | done (exception to the 1/day rule) |
| 2026-10-10 | [Repository pattern + Unit of Work (in-memory / SQLite backends)](2026-10-10/problem.md) | `backend` / `system-design` / `python` | done |
| 2026-10-11 | [Semantic cache for LLM calls: measured hit-rate/wrong-answer trade-off](2026-10-11/problem.md) | `genai-agentic` | done |
| 2026-10-11 (2nd) | [Prompt-injection detection for a tool-calling agent](2026-10-11b/problem.md) | `genai-agentic` / `security` | done (exception to the 1/day rule) |
| 2026-10-13 | [Concurrency models in Python, measured: threading vs multiprocessing vs asyncio](2026-10-13/problem.md) | `python` | done |
| 2026-10-14 | [TOTP from scratch: RFC test vectors, replay protection, measured brute-force cost](2026-10-14/problem.md) | `security` | done |
| 2026-10-15 | [Descriptor protocol from scratch: property/classmethod/staticmethod, checked for parity](2026-10-15/problem.md) | `python` | done |
| 2026-10-22 | [LFU cache (O(1)), with the staleness-pollution weakness measured against LRU](2026-10-22/problem.md) | `dsa` | done |
| 2026-10-23 | [Circuit breaker (closed/open/half-open), measured against naive retry-with-backoff](2026-10-23/problem.md) | `backend` / `system-design` | done |
| 2026-10-24 | [Context-window truncation strategies, measured against a buried-fact recall task](2026-10-24/problem.md) | `genai-agentic` | done |
| 2026-11-06 | [Timing-attack resistant string comparison, measured via a simulated side channel](2026-11-06/problem.md) | `security` | done |
| 2026-11-16 | [`__slots__` memory savings, measured against a regular dict-backed class](2026-11-16/problem.md) | `python` | done |
| 2026-11-18 | [Token allocation strategies across competing context pools](2026-11-18/problem.md) | `genai-agentic` | done |
| 2026-11-19 | [HMAC webhook signature verification with replay protection](2026-11-19/problem.md) | `security` | done |
| 2026-11-20 | [Context manager protocol: class-based vs @contextmanager, and the missing-try/finally leak](2026-11-20/problem.md) | `python` | done |
| 2026-11-21 | [Fenwick tree vs naive prefix-sum structures, measured by exact operation counts](2026-11-21/problem.md) | `dsa` | done |
| 2026-11-23 | [Idempotency-key charge semantics, measured against naive retry duplication](2026-11-23/problem.md) | `system-design` | done |
| 2026-11-24 | [Path traversal (zip-slip) defense, measured against an attack-string corpus](2026-11-24/problem.md) | `security` | done |
| 2026-11-30 | [Reference cycles, weak references, and garbage collection, measured with weakref.finalize](2026-11-30/problem.md) | `python` | done |
| 2026-12-01 | [SQL injection defense: parameterized vs string-formatted queries, measured against an injection corpus](2026-12-01/problem.md) | `security` | done |
| 2026-12-02 | [System prompt architecture: deterministic block composition and a measured trust boundary](2026-12-02/problem.md) | `genai-agentic` | in-progress |

Update this table on the same day a problem is solved. `Status` is one of: `done`, `in-progress`, `skipped (reason)`.

## Guidelines for Consistency

- Commit daily. Each day's work should land in version control the day it's done, not batched later.
- No copy-pasted solutions without independent implementation and understanding — the goal is retained skill, not a checked box.
- Revisit weak categories deliberately rather than defaulting to comfortable ones.
- If a problem is reattempted later (e.g. after learning a better approach), add a new dated entry rather than editing history — the tracker should reflect actual progress over time.
- Keep write-ups terse and technical. No filler, no motivational language — this is a working reference, not a journal.
