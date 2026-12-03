"""The ledger: every change to stock is an event in an append-only log.

Current stock is never stored. It is derived by replaying the log (see
ADR 0001). Each user command appends one or more events that share a command
id ("cmd"). Undo appends an "undone" event that names a command id, and replay
skips every event of an undone command.

Invariants, checked before anything is appended:
  * Stock never goes negative.
  * A command appends all of its events or none of them. If a command fails
    validation, the log and the data file are left exactly as they were.
"""

import re
from dataclasses import dataclass, field

from stockroom import storage
from stockroom.errors import StockroomError

SKU_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9-]*$")


def normalize_sku(raw):
    """SKUs are case-insensitive. We store them upper-case with no spaces."""
    sku = raw.strip().upper()
    if not SKU_PATTERN.match(sku):
        raise StockroomError(
            f"invalid SKU {raw!r}: use letters, digits and dashes, starting with a letter or digit"
        )
    return sku


def _positive_int(value, what):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise StockroomError(f"{what} must be a positive whole number, got {value!r}")
    return value


@dataclass
class Item:
    sku: str
    name: str
    reorder_at: int


@dataclass
class State:
    items: dict = field(default_factory=dict)  # sku -> Item
    stock: dict = field(default_factory=dict)  # sku -> int

    def qty(self, sku):
        return self.stock.get(sku, 0)


def replay(events):
    """Build the current State from the event log."""
    undone = {e["target"] for e in events if e["type"] == "undone"}
    state = State()
    for event in events:
        if event["cmd"] in undone or event["type"] == "undone":
            continue
        kind = event["type"]
        if kind == "item_added":
            state.items[event["sku"]] = Item(event["sku"], event["name"], event["reorder_at"])
            state.stock.setdefault(event["sku"], 0)
        elif kind == "received":
            state.stock[event["sku"]] = state.qty(event["sku"]) + event["qty"]
        elif kind == "removed":
            state.stock[event["sku"]] = state.qty(event["sku"]) - event["qty"]
        else:
            raise StockroomError(f"unknown event type {kind!r} in data file")
    return state


class Ledger:
    def __init__(self, path):
        self.path = path
        self.data = storage.load(path)

    @property
    def events(self):
        return self.data["events"]

    @property
    def state(self):
        return replay(self.events)

    def _next_cmd(self):
        return max((e["cmd"] for e in self.events), default=0) + 1

    def _commit(self, new_events):
        """Append all events of one command under one command id, then save."""
        cmd = self._next_cmd()
        for event in new_events:
            event["cmd"] = cmd
        self.events.extend(new_events)
        storage.save(self.path, self.data)
        return cmd

    def _require_item(self, state, sku):
        if sku not in state.items:
            raise StockroomError(f"unknown SKU {sku}; add it first with 'item add'")

    # Commands -----------------------------------------------------------

    def add_item(self, sku, name, reorder_at=0):
        sku = normalize_sku(sku)
        name = name.strip()
        if not name:
            raise StockroomError("item name cannot be empty")
        if isinstance(reorder_at, bool) or not isinstance(reorder_at, int) or reorder_at < 0:
            raise StockroomError(f"reorder level must be zero or more, got {reorder_at!r}")
        if sku in self.state.items:
            raise StockroomError(f"SKU {sku} already exists")
        self._commit([{"type": "item_added", "sku": sku, "name": name, "reorder_at": reorder_at}])
        return sku

    def receive(self, sku, qty):
        sku = normalize_sku(sku)
        qty = _positive_int(qty, "quantity")
        self._require_item(self.state, sku)
        self._commit([{"type": "received", "sku": sku, "qty": qty}])

    def remove(self, sku, qty):
        sku = normalize_sku(sku)
        qty = _positive_int(qty, "quantity")
        state = self.state
        self._require_item(state, sku)
        have = state.qty(sku)
        if qty > have:
            raise StockroomError(f"cannot remove {qty} of {sku}: only {have} in stock")
        self._commit([{"type": "removed", "sku": sku, "qty": qty}])

    def undo(self):
        """Undo the most recent command that is not already undone.

        Returns a short description of what was undone.
        """
        undone = {e["target"] for e in self.events if e["type"] == "undone"}
        undo_cmds = {e["cmd"] for e in self.events if e["type"] == "undone"}
        candidates = [
            e["cmd"] for e in self.events if e["cmd"] not in undone and e["cmd"] not in undo_cmds
        ]
        if not candidates:
            raise StockroomError("nothing to undo")
        target = max(candidates)
        target_events = [e for e in self.events if e["cmd"] == target]
        # Undoing must not drive stock negative (for example, undoing a receive
        # after the stock was already removed).
        remaining = [e for e in self.events if e["cmd"] != target]
        after = replay(remaining + [{"type": "undone", "target": target, "cmd": -1}])
        for sku, qty in after.stock.items():
            if qty < 0:
                raise StockroomError(
                    f"cannot undo: it would leave {sku} at {qty}. Undo later commands first."
                )
        for sku in {e.get("sku") for e in target_events if e["type"] == "item_added"}:
            if any(e.get("sku") == sku for e in remaining if e["cmd"] not in undone):
                raise StockroomError(f"cannot undo adding {sku}: later commands use it")
        self._commit([{"type": "undone", "target": target}])
        return describe(target_events)


def describe(events):
    parts = []
    for e in events:
        if e["type"] == "item_added":
            parts.append(f"add item {e['sku']}")
        elif e["type"] == "received":
            parts.append(f"receive {e['qty']} {e['sku']}")
        elif e["type"] == "removed":
            parts.append(f"remove {e['qty']} {e['sku']}")
        else:
            parts.append(e["type"])
    return ", ".join(parts)
