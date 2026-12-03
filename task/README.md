# stockroom

A small command-line inventory tool for our bike repair shop. It tracks what
parts we have, warns when something is running low, and keeps a full history
of every change so mistakes can be undone.

Python 3.11 or newer. No third-party packages.

## Quick start

```
python3 -m stockroom item add CHAIN-11 "11-speed chain" --reorder-at 5
python3 -m stockroom receive CHAIN-11 20
python3 -m stockroom remove CHAIN-11 3
python3 -m stockroom list
python3 -m stockroom low-stock
python3 -m stockroom undo
```

Data lives in `./stockroom.json`. Use `--data PATH` or set `STOCKROOM_DATA` to
use another file.

## Commands

| Command | What it does |
| --- | --- |
| `item add SKU NAME [--reorder-at N]` | Add an item to the catalogue. `N` is the low-stock level (0 means never low). |
| `receive SKU QTY` | Add stock. |
| `remove SKU QTY` | Take stock out. Fails if it would go below zero. |
| `list [--json]` | Stock for every item. |
| `search TEXT [--json]` | Items whose SKU or name contains `TEXT`. |
| `low-stock [--json]` | Items at or below their reorder level. |
| `undo` | Undo the last command. |
| `export csv [--out FILE]` | Stock as CSV. |

SKUs are case-insensitive and stored upper-case.

Errors print `error: ...` to stderr and exit with code 2.

## Development

Run the tests:

```
python3 -m unittest
```

Read `CONTRIBUTING.md` and the design records in `docs/adr/` before changing
anything structural.
