"""Read-only views of a State. Nothing here changes data."""

import csv


def stock_rows(state):
    """One row per item, sorted by SKU."""
    return [
        {"sku": item.sku, "name": item.name, "qty": state.qty(item.sku), "reorder_at": item.reorder_at}
        for item in sorted(state.items.values(), key=lambda i: i.sku)
    ]


def search(state, text):
    """Items whose SKU or name contains text, case-insensitive."""
    needle = text.strip().lower()
    return [r for r in stock_rows(state) if needle in r["sku"].lower() or needle in r["name"].lower()]


def low_stock(state):
    """Items at or below their reorder level. Items with reorder level 0 are never low."""
    return [r for r in stock_rows(state) if r["reorder_at"] > 0 and r["qty"] <= r["reorder_at"]]


def write_csv(state, out):
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["sku", "name", "qty", "reorder_at"])
    for row in stock_rows(state):
        writer.writerow([row["sku"], row["name"], row["qty"], row["reorder_at"]])
