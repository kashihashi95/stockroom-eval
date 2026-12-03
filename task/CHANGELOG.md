# Changelog

## 0.4.0 (2026-09-14)

- `export csv` now includes the reorder level.
- `--data` can be set with the `STOCKROOM_DATA` environment variable.

## 0.3.0 (2026-07-02)

- Undo now reverts a whole command, not a single event. Events carry a
  command id (`cmd`).
- Data file schema version 2. Version 1 files are migrated on load.

## 0.2.0 (2026-05-20)

- `low-stock` report and per-item reorder levels.
- `--json` on every read command.

## 0.1.0 (2026-04-08)

- First version: items, receive, remove, list, search.
