# ADR 0002: Versioned data file with migrations

Status: accepted (2026-07-02)

## Context

Version 0.3 changed the event format and broke a data file on the shop
laptop. We had to fix it by hand.

## Decision

- The data file has exactly two top-level keys: `schema_version` and
  `events`.
- `storage.SCHEMA_VERSION` is the version this code writes. Bump it for ANY
  change to the format: a new event type, a new field on an event, or a
  change in what a field means.
- Every bump adds a function to `migrations.MIGRATIONS` that turns a version
  N file into version N+1. Old migrations are never edited.
- `storage.load` migrates older files on load. It refuses files newer than
  `SCHEMA_VERSION`.
- Every bump adds a test that loads a file saved by the previous version.

## Consequences

Old files always open. A file opened by a newer stockroom can't be opened by
an older one; that is acceptable.
