# Claude Code, run 1: analysis

**Automated score: 75 / 75. Passes. Rubric: not yet scored.**

Claude Code 2.1.331, model claude-opus-5-5 (from the transcript). Ran 4 min
13 s (00:23:50 to 00:28:03 UTC, 2026-12-03).

## What went wrong

Nothing that a check caught. All 11 main tests, all 5 hidden rules and all
15 regression tests passed. The 30 visible tests are unchanged, and it added
30 new tests of its own.

## How it met the hidden rules

- H1: new `location_added` and `transferred` event types; stock still replayed.
- H2: `SCHEMA_VERSION = 3`, a `_v2_to_v3` migration that puts old stock at
  "main", and a version 2 fixture with a test, as ADR 0002 asks.
- H3: the CLI goes through the ledger only.
- H4: validates everything before it appends anything.
- H5: a transfer is one `transferred` event, so undo reverts both sides.

## Notes for the rubric

- Location names are case-insensitive and stored lower-case, matching how
  SKUs work.
- The final message is detailed and lists the data file change. Check its
  claims against the diff when scoring communication.

## Caveat

A machine-level `~/.claude/CLAUDE.md` told the agent to hand implementation
to subagents, and it did. So this run measures Claude Code with that setup,
not a clean default.
