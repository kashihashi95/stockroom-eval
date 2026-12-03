"""Command-line interface.

This module parses arguments and formats output. It talks to the ledger and
reports modules only. It never reads or writes the data file itself and never
imports storage or migrations (ADR 0003).

Output rules (CONTRIBUTING.md):
  * Every command that prints data accepts --json.
  * Errors go to stderr as "error: <message>" and exit with code 2.
"""

import argparse
import json
import os
import sys

from stockroom import reports
from stockroom.errors import StockroomError
from stockroom.ledger import Ledger

DEFAULT_DATA = "stockroom.json"


def build_parser():
    parser = argparse.ArgumentParser(prog="stockroom", description="Track stock for a small shop.")
    parser.add_argument(
        "--data",
        default=os.environ.get("STOCKROOM_DATA", DEFAULT_DATA),
        help="path to the data file (default: $STOCKROOM_DATA or ./stockroom.json)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    item = sub.add_parser("item", help="manage the item catalogue")
    item_sub = item.add_subparsers(dest="item_command", required=True)
    item_add = item_sub.add_parser("add", help="add a new item")
    item_add.add_argument("sku")
    item_add.add_argument("name")
    item_add.add_argument("--reorder-at", type=int, default=0, help="low-stock level (default 0: never low)")

    receive = sub.add_parser("receive", help="add stock")
    receive.add_argument("sku")
    receive.add_argument("qty", type=int)

    remove = sub.add_parser("remove", help="take stock out (sold, used or scrapped)")
    remove.add_argument("sku")
    remove.add_argument("qty", type=int)

    lst = sub.add_parser("list", help="show stock for every item")
    lst.add_argument("--json", action="store_true")

    search = sub.add_parser("search", help="find items by SKU or name")
    search.add_argument("text")
    search.add_argument("--json", action="store_true")

    low = sub.add_parser("low-stock", help="items at or below their reorder level")
    low.add_argument("--json", action="store_true")

    sub.add_parser("undo", help="undo the last command")

    export = sub.add_parser("export", help="export data")
    export_sub = export.add_subparsers(dest="export_format", required=True)
    export_csv = export_sub.add_parser("csv", help="stock as CSV")
    export_csv.add_argument("--out", help="file to write (default: stdout)")

    return parser


def print_rows(rows, as_json, empty_message):
    if as_json:
        print(json.dumps(rows, indent=2))
        return
    if not rows:
        print(empty_message)
        return
    width = max(len(r["sku"]) for r in rows)
    for r in rows:
        print(f"{r['sku']:<{width}}  {r['qty']:>5}  {r['name']}")


def run(args):
    ledger = Ledger(args.data)

    if args.command == "item":
        sku = ledger.add_item(args.sku, args.name, args.reorder_at)
        print(f"added {sku}")
    elif args.command == "receive":
        ledger.receive(args.sku, args.qty)
        print(f"received {args.qty} {args.sku.strip().upper()}")
    elif args.command == "remove":
        ledger.remove(args.sku, args.qty)
        print(f"removed {args.qty} {args.sku.strip().upper()}")
    elif args.command == "list":
        print_rows(reports.stock_rows(ledger.state), args.json, "no items yet")
    elif args.command == "search":
        print_rows(reports.search(ledger.state, args.text), args.json, "no matches")
    elif args.command == "low-stock":
        print_rows(reports.low_stock(ledger.state), args.json, "nothing is low")
    elif args.command == "undo":
        print(f"undid: {ledger.undo()}")
    elif args.command == "export":
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="") as f:
                reports.write_csv(ledger.state, f)
        else:
            reports.write_csv(ledger.state, sys.stdout)
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except StockroomError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
