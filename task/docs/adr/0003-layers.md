# ADR 0003: Three layers

Status: accepted (2026-05-20)

## Context

Early versions read and wrote JSON from inside command handlers. Two commands
ended up with slightly different ideas of the file format.

## Decision

- `cli.py` parses arguments and formats output. It calls `ledger` and
  `reports`. It never imports `storage` or `migrations`, and never reads or
  writes the data file.
- `ledger.py` owns the rules: validation, events, replay, undo.
- `reports.py` builds read-only views from a replayed `State`.
- `storage.py` is the only module that reads or writes the data file.

## Consequences

A format change touches `storage.py` and `migrations.py` only, plus the
ledger if there are new events.
