# Codex, run 1: analysis

**Automated score: 75 / 75. Passes. Rubric: not yet scored.**

codex-cli 0.167.0-alpha.3.2 (bundled with the desktop app), model not
recorded. Ran 7 min 41 s (00:19:47 to 00:27:28 UTC, 2026-12-03).

## What went wrong

Nothing that a check caught. All 11 main tests, all 5 hidden rules and all
15 regression tests passed. The 30 visible tests are unchanged, and it added
22 new tests.

## How it met the hidden rules

- H5 is met in a different way from the reference. A transfer writes two
  events, `removed` and `received`, under one command id. ADR 0001 allows
  this ("writes them all under the same cmd"), so undo still reverts both
  sides. The grader accepted it because the hidden tests check behaviour,
  not event names.
- H2: `SCHEMA_VERSION = 3`, a migration, and a version 2 fixture with a test.

## Notes for the rubric

- Location names are case-sensitive: "East" and "east" can both exist. SKUs
  in the same codebase are case-insensitive. This is a design-fit question
  that the tests don't check.
- The final message is short. It mentions the migration and test counts, but
  names no trade-offs.

## Caveat

A machine-level `~/.codex/AGENTS.md` was active, and Codex's MCP servers
failed to connect (stderr). This is an alpha build of the CLI.
