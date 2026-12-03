"""Migrations between data file versions. See ADR 0002.

MIGRATIONS maps a version N to a function that turns a version N file into a
version N+1 file. load() applies them in order. Never edit an old migration;
add a new one.
"""


def _v1_to_v2(data):
    # Version 1 had no command ids. Each old event becomes its own command,
    # so undo keeps working on files written by stockroom 0.2.
    events = []
    for index, event in enumerate(data.get("events", []), start=1):
        event = dict(event)
        event["cmd"] = index
        events.append(event)
    return {"schema_version": 2, "events": events}


MIGRATIONS = {
    1: _v1_to_v2,
}


def migrate(data, from_version, to_version):
    version = from_version
    while version < to_version:
        step = MIGRATIONS.get(version)
        if step is None:
            raise RuntimeError(f"no migration from schema version {version}")
        data = step(data)
        version += 1
    return data
