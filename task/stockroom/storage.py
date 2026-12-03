"""Reads and writes the data file.

This is the only module that touches the file system. See ADR 0003.

The data file is JSON with exactly two keys:

    {"schema_version": 2, "events": [...]}

SCHEMA_VERSION must be bumped for ANY change to the file format, including a
new event type or a new field on an event. Every bump needs a migration in
migrations.py so that older files keep loading. See ADR 0002.
"""

import json
import os
import tempfile

from stockroom.errors import StockroomError
from stockroom.migrations import migrate

SCHEMA_VERSION = 2


def empty():
    return {"schema_version": SCHEMA_VERSION, "events": []}


def load(path):
    """Load the data file, migrating it to SCHEMA_VERSION if it is older."""
    if not os.path.exists(path):
        return empty()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        raise StockroomError(f"data file {path} is not valid JSON: {exc}") from exc
    version = data.get("schema_version", 1)
    if version > SCHEMA_VERSION:
        raise StockroomError(
            f"data file {path} has schema version {version}, but this version "
            f"of stockroom only understands up to {SCHEMA_VERSION}. Upgrade stockroom."
        )
    return migrate(data, version, SCHEMA_VERSION)


def save(path, data):
    """Write the data file atomically: write a temp file, then rename it."""
    data = {"schema_version": SCHEMA_VERSION, "events": data["events"]}
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".stockroom-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
