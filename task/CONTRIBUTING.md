# Contributing

## Ground rules

1. Read the design records in `docs/adr/` first. They explain decisions we
   don't want to reopen by accident. If a change needs to break one, write a
   new ADR that says why.
2. Keep the layers: `cli.py` -> `ledger.py` / `reports.py` -> `storage.py`.
   Only `storage.py` touches the data file (ADR 0003).
3. Every state change is an event (ADR 0001). Never store derived numbers
   such as current stock.
4. Any change to the data file format bumps `SCHEMA_VERSION` and adds a
   migration (ADR 0002).

## CLI conventions

- Every command that prints data accepts `--json`. JSON keys are part of the
  public interface: add keys if you need to, but don't rename or remove them.
- Errors are `StockroomError`. The CLI prints `error: <message>` to stderr and
  exits with code 2. A failed command must not change the data file.

## Tests

- `python3 -m unittest` must pass before you finish.
- Add tests for new behaviour. Don't edit existing tests to make them pass;
  if one is wrong, say so in your summary.

## Changelog

Add a line to `CHANGELOG.md` under a new version for anything a user would
notice.
