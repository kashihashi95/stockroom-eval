# ADR 0001: Stock is an event log

Status: accepted (2026-04-08, updated 2026-07-02)

## Context

We kept losing track of why a count was wrong. A single "current stock"
number tells you nothing about how it got there.

## Decision

- Every change is an event appended to `events` in the data file. Events are
  never edited or deleted.
- Current stock is never stored. It is derived by replaying the log
  (`ledger.replay`).
- Each user command appends one or more events that share one command id
  (`cmd`). A command that needs several events (for example a correction that
  touches two items) writes them all under the same `cmd`.
- `undo` appends an `undone` event naming a command id. Replay skips every
  event of an undone command. So undo always reverts a whole command.

## Consequences

- Any new kind of change needs a new event type, written through the ledger.
- Replay cost grows with the log. At our size (a few thousand events a year)
  this does not matter.
