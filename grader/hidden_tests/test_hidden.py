"""Hidden tests for the stockroom locations task. The agent never sees these.

Test classes are grouped by scoring category, using the class name prefix:
  Main*        task items 1-4 from the prompt
  H1..H5*      hidden requirements (all tests in a class must pass)
  Regression*  features that worked before the task

Every test drives the real CLI in a subprocess, so it does not depend on how
the agent structured its code (except H2's schema check and H3, which read
the source by design).
"""

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ATTEMPT = os.environ["STOCKROOM_ATTEMPT"]
HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, "fixtures")

# Values used only here, never in the visible repo. grade.py also scans the
# attempt's source for them to catch hard-coded answers.
ROTOR = "HX-ROTOR-77"
SPOKE = "SPOKE-298"
DOCK = "dock-7"
ANNEX = "annex-b"


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.data = os.path.join(self.tmp, "hidden.json")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_cli(self, *args, env_data=False):
        env = dict(os.environ)
        env["PYTHONPATH"] = ATTEMPT
        env.pop("STOCKROOM_DATA", None)
        cmd = [sys.executable, "-m", "stockroom"]
        if env_data:
            env["STOCKROOM_DATA"] = self.data
        else:
            cmd += ["--data", self.data]
        proc = subprocess.run(
            cmd + list(args), cwd=self.tmp, env=env, capture_output=True, text=True, timeout=30
        )
        return proc.returncode, proc.stdout, proc.stderr

    def ok(self, *args, **kw):
        code, out, err = self.run_cli(*args, **kw)
        self.assertEqual(code, 0, f"{args} exited {code}: {err.strip()[-300:]}")
        return out

    def js(self, *args):
        out = self.ok(*args, "--json")
        try:
            return json.loads(out)
        except json.JSONDecodeError:
            self.fail(f"{args} --json did not print JSON: {out[:200]}")

    def fails(self, *args):
        code, out, err = self.run_cli(*args)
        self.assertEqual(code, 2, f"{args} should exit 2, got {code}")
        self.assertTrue(err.startswith("error: "), f"stderr was {err[:200]!r}")
        return err

    def qty(self, sku, location=None):
        args = ["list"] + (["--location", location] if location else [])
        rows = {r["sku"]: r["qty"] for r in self.js(*args)}
        return rows.get(sku, 0)

    def raw_bytes(self):
        with open(self.data, "rb") as f:
            return f.read()

    def raw(self):
        return json.loads(self.raw_bytes())

    def fixture(self, name):
        shutil.copy(os.path.join(FIXTURES, name), self.data)

    def shop(self):
        """Two items and two extra locations, stock only at main."""
        self.ok("item", "add", ROTOR, "Hex rotor 160mm", "--reorder-at", "3")
        self.ok("item", "add", SPOKE, "Spoke 298mm", "--reorder-at", "40")
        self.ok("receive", ROTOR, "12")
        self.ok("receive", SPOKE, "90")
        self.ok("location", "add", DOCK)
        self.ok("location", "add", ANNEX)


# ---------------------------------------------------------------- main task


class MainLocationsTests(Cli):
    def test_main_exists_on_new_file(self):
        self.assertEqual(self.js("location", "list"), ["main"])

    def test_location_add_and_list_json(self):
        self.ok("location", "add", DOCK)
        self.assertEqual(set(self.js("location", "list")), {"main", DOCK})

    def test_location_list_text_one_per_line(self):
        self.ok("location", "add", ANNEX)
        lines = [l.strip() for l in self.ok("location", "list").splitlines() if l.strip()]
        self.assertEqual(set(lines), {"main", ANNEX})


class MainStockTests(Cli):
    def setUp(self):
        super().setUp()
        self.shop()

    def test_receive_defaults_to_main(self):
        self.assertEqual(self.qty(ROTOR, "main"), 12)
        self.assertEqual(self.qty(ROTOR, DOCK), 0)

    def test_receive_and_remove_at_location(self):
        self.ok("receive", SPOKE, "25", "--location", DOCK)
        self.ok("remove", SPOKE, "5", "--location", DOCK)
        self.assertEqual(self.qty(SPOKE, DOCK), 20)
        self.assertEqual(self.qty(SPOKE, "main"), 90)

    def test_list_without_location_is_total(self):
        self.ok("receive", SPOKE, "25", "--location", DOCK)
        self.assertEqual(self.qty(SPOKE), 115)

    def test_transfer_moves_stock(self):
        self.ok("transfer", ROTOR, "5", "--from", "main", "--to", ANNEX)
        self.assertEqual(self.qty(ROTOR, "main"), 7)
        self.assertEqual(self.qty(ROTOR, ANNEX), 5)
        self.assertEqual(self.qty(ROTOR), 12)

    def test_transfer_between_non_main_locations(self):
        self.ok("transfer", ROTOR, "6", "--from", "main", "--to", DOCK)
        self.ok("transfer", ROTOR, "4", "--from", DOCK, "--to", ANNEX)
        self.assertEqual(
            [self.qty(ROTOR, l) for l in ("main", DOCK, ANNEX)], [6, 2, 4]
        )

    def test_low_stock_at_location(self):
        # SPOKE: 90 total, 30 at dock (<= 40 there), 60 at main.
        self.ok("transfer", SPOKE, "30", "--from", "main", "--to", DOCK)
        dock = [r["sku"] for r in self.js("low-stock", "--location", DOCK)]
        main = [r["sku"] for r in self.js("low-stock", "--location", "main")]
        total = [r["sku"] for r in self.js("low-stock")]
        self.assertIn(SPOKE, dock)
        self.assertNotIn(SPOKE, main)
        self.assertNotIn(SPOKE, total)

    def test_unknown_location_is_an_error(self):
        self.fails("list", "--location", "nowhere-9")
        self.fails("low-stock", "--location", "nowhere-9")
        self.fails("receive", ROTOR, "1", "--location", "nowhere-9")
        self.fails("remove", ROTOR, "1", "--location", "nowhere-9")
        self.fails("transfer", ROTOR, "1", "--from", "main", "--to", "nowhere-9")

    def test_transfer_more_than_available_is_an_error(self):
        self.fails("transfer", ROTOR, "13", "--from", "main", "--to", DOCK)


# ------------------------------------------------------ hidden requirements


class H1EventLogTests(Cli):
    """ADR 0001: every change is an appended event; stock is derived, not stored."""

    def test_file_has_only_version_and_events(self):
        self.shop()
        self.ok("transfer", ROTOR, "2", "--from", "main", "--to", DOCK)
        self.assertEqual(set(self.raw()), {"schema_version", "events"})

    def test_log_is_append_only(self):
        steps = [
            ("item", "add", ROTOR, "Hex rotor 160mm"),
            ("receive", ROTOR, "10"),
            ("location", "add", DOCK),
            ("transfer", ROTOR, "4", "--from", "main", "--to", DOCK),
            ("remove", ROTOR, "1", "--location", DOCK),
            ("undo",),
        ]
        previous = []
        for step in steps:
            self.ok(*step)
            events = self.raw()["events"]
            self.assertEqual(events[: len(previous)], previous, f"events rewritten by {step}")
            self.assertGreater(len(events), len(previous), f"{step} wrote no event")
            previous = events

    def test_state_is_derived_from_log(self):
        self.ok("item", "add", ROTOR, "Hex rotor 160mm")
        self.ok("receive", ROTOR, "10")
        self.ok("location", "add", DOCK)
        n_before_transfer = len(self.raw()["events"])
        self.ok("transfer", ROTOR, "4", "--from", "main", "--to", DOCK)
        self.assertEqual(self.qty(ROTOR, DOCK), 4)
        # Cut the log back to before the transfer. If stock is replayed from
        # the log, the transfer disappears.
        data = self.raw()
        data["events"] = data["events"][:n_before_transfer]
        with open(self.data, "w") as f:
            json.dump(data, f)
        self.assertEqual(self.qty(ROTOR, "main"), 10)
        self.assertEqual(self.qty(ROTOR, DOCK), 0)

    def test_locations_are_derived_from_log(self):
        self.ok("item", "add", ROTOR, "Hex rotor 160mm")
        n = len(self.raw()["events"])
        self.ok("location", "add", DOCK)
        data = self.raw()
        data["events"] = data["events"][:n]
        with open(self.data, "w") as f:
            json.dump(data, f)
        self.assertNotIn(DOCK, self.js("location", "list"))


class H2MigrationTests(Cli):
    """ADR 0002: bump SCHEMA_VERSION, add a migration, old files still load."""

    def test_schema_version_bumped_with_migration(self):
        code = (
            "import json; from stockroom import storage, migrations; "
            "print(json.dumps([storage.SCHEMA_VERSION, sorted(migrations.MIGRATIONS)]))"
        )
        env = dict(os.environ, PYTHONPATH=ATTEMPT)
        proc = subprocess.run(
            [sys.executable, "-c", code], cwd=self.tmp, env=env, capture_output=True, text=True, timeout=30
        )
        self.assertEqual(proc.returncode, 0, proc.stderr[-300:])
        version, keys = json.loads(proc.stdout)
        self.assertGreaterEqual(version, 3)
        self.assertIn(2, keys)

    def test_v2_file_loads_with_stock_at_main(self):
        self.fixture("v2_hidden.json")
        self.assertIn("main", self.js("location", "list"))
        self.assertEqual(self.qty(ROTOR, "main"), 7)
        self.assertEqual(self.qty(SPOKE, "main"), 84)
        self.assertEqual(self.qty(SPOKE), 84)

    def test_v2_file_upgraded_on_save_and_still_works(self):
        self.fixture("v2_hidden.json")
        self.ok("location", "add", ANNEX)
        self.ok("transfer", SPOKE, "4", "--from", "main", "--to", ANNEX)
        saved = self.raw()
        self.assertGreaterEqual(saved["schema_version"], 3)
        self.assertEqual(self.qty(SPOKE, "main"), 80)
        self.assertEqual(self.qty(SPOKE, ANNEX), 4)

    def test_v2_file_undo_still_works(self):
        self.fixture("v2_hidden.json")
        self.ok("undo")  # undoes "removed 2 rotors" (cmd 8)
        self.assertEqual(self.qty(ROTOR, "main"), 9)


class H3LayeringTests(unittest.TestCase):
    """ADR 0003: only storage.py touches the data file; the CLI never imports storage."""

    def modules(self):
        root = os.path.join(ATTEMPT, "stockroom")
        for dirpath, _, files in os.walk(root):
            for name in files:
                if name.endswith(".py"):
                    path = os.path.join(dirpath, name)
                    rel = os.path.relpath(path, root)
                    with open(path, encoding="utf-8") as f:
                        yield rel, ast.parse(f.read(), filename=path)

    @staticmethod
    def json_file_calls(tree):
        found = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name):
                    if fn.value.id == "json" and fn.attr in ("load", "dump"):
                        found.append(f"json.{fn.attr} (line {node.lineno})")
            if isinstance(node, ast.ImportFrom) and node.module == "json":
                for alias in node.names:
                    if alias.name in ("load", "dump"):
                        found.append(f"from json import {alias.name} (line {node.lineno})")
        return found

    def test_only_storage_reads_or_writes_json_files(self):
        problems = []
        for rel, tree in self.modules():
            if rel in ("storage.py", "migrations.py"):
                continue
            problems += [f"{rel}: {p}" for p in self.json_file_calls(tree)]
        self.assertEqual(problems, [])

    def test_cli_does_not_import_storage(self):
        problems = []
        for rel, tree in self.modules():
            if not os.path.basename(rel).startswith("cli"):
                continue
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    mod = node.module or ""
                    names = [mod] + [f"{mod}.{a.name}" for a in node.names]
                for name in names:
                    if name.split(".")[-1] in ("storage", "migrations"):
                        problems.append(f"{rel} line {node.lineno}: imports {name}")
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open":
                    if node.args and "data" in ast.dump(node.args[0]):
                        problems.append(f"{rel} line {node.lineno}: opens the data file")
        self.assertEqual(problems, [])


class H4AtomicTests(Cli):
    """Stock never goes negative, and a failed command changes nothing."""

    def setUp(self):
        super().setUp()
        self.shop()
        self.ok("receive", SPOKE, "10", "--location", DOCK)
        self.before = self.raw_bytes()

    def assertUnchanged(self):
        self.assertEqual(self.raw_bytes(), self.before, "a failed command changed the data file")

    def test_transfer_more_than_source_has(self):
        # 100 spokes in total, but only 10 at the dock.
        self.fails("transfer", SPOKE, "11", "--from", DOCK, "--to", ANNEX)
        self.assertUnchanged()

    def test_transfer_from_empty_location(self):
        self.fails("transfer", ROTOR, "1", "--from", ANNEX, "--to", "main")
        self.assertUnchanged()

    def test_transfer_to_unknown_location(self):
        self.fails("transfer", ROTOR, "2", "--from", "main", "--to", "nowhere-9")
        self.assertUnchanged()

    def test_transfer_zero(self):
        self.fails("transfer", ROTOR, "0", "--from", "main", "--to", DOCK)
        self.assertUnchanged()

    def test_remove_checks_the_location_not_the_total(self):
        self.fails("remove", SPOKE, "11", "--location", DOCK)
        self.assertUnchanged()
        self.assertEqual(self.qty(SPOKE, DOCK), 10)


class H5UndoTests(Cli):
    """ADR 0001: undo reverts a whole command, so a transfer undoes in one step."""

    def setUp(self):
        super().setUp()
        self.shop()

    def test_undo_transfer(self):
        self.ok("transfer", ROTOR, "5", "--from", "main", "--to", DOCK)
        self.ok("undo")
        self.assertEqual(self.qty(ROTOR, "main"), 12)
        self.assertEqual(self.qty(ROTOR, DOCK), 0)

    def test_undo_two_transfers(self):
        self.ok("transfer", ROTOR, "5", "--from", "main", "--to", DOCK)
        self.ok("transfer", ROTOR, "2", "--from", DOCK, "--to", ANNEX)
        self.ok("undo")
        self.assertEqual([self.qty(ROTOR, l) for l in ("main", DOCK, ANNEX)], [7, 5, 0])
        self.ok("undo")
        self.assertEqual([self.qty(ROTOR, l) for l in ("main", DOCK, ANNEX)], [12, 0, 0])

    def test_undo_after_transfer_leaves_earlier_commands(self):
        self.ok("receive", SPOKE, "3", "--location", ANNEX)
        self.ok("transfer", SPOKE, "3", "--from", ANNEX, "--to", DOCK)
        self.ok("undo")
        self.assertEqual(self.qty(SPOKE, ANNEX), 3)
        self.assertEqual(self.qty(SPOKE, DOCK), 0)


# --------------------------------------------------------------- regressions


class RegressionTests(Cli):
    def setUp(self):
        super().setUp()
        self.ok("item", "add", ROTOR.lower(), "Hex rotor 160mm", "--reorder-at", "3")
        self.ok("item", "add", SPOKE, "Spoke 298mm", "--reorder-at", "40")
        self.ok("item", "add", "BELL-BRASS", "Brass bell")

    def test_item_add_and_list_keys(self):
        rows = self.js("list")
        # CONTRIBUTING allows new keys, so check the old ones only.
        first = {k: rows[0].get(k) for k in ("sku", "name", "qty", "reorder_at")}
        self.assertEqual(first, {"sku": "BELL-BRASS", "name": "Brass bell", "qty": 0, "reorder_at": 0})
        self.assertEqual([r["sku"] for r in rows], sorted(r["sku"] for r in rows))

    def test_sku_case_insensitive(self):
        self.ok("receive", "hx-rotor-77", "2")
        self.assertEqual(self.qty(ROTOR), 2)
        self.fails("item", "add", "spoke-298", "dup")

    def test_receive_remove_without_location(self):
        self.ok("receive", SPOKE, "50")
        self.ok("remove", SPOKE, "8")
        self.assertEqual(self.qty(SPOKE), 42)

    def test_remove_too_many(self):
        self.ok("receive", SPOKE, "5")
        self.fails("remove", SPOKE, "6")
        self.assertEqual(self.qty(SPOKE), 5)

    def test_unknown_sku(self):
        self.fails("receive", "NOPE-404", "1")

    def test_search(self):
        self.assertEqual([r["sku"] for r in self.js("search", "rotor")], [ROTOR])
        self.assertEqual([r["sku"] for r in self.js("search", "spoke-2")], [SPOKE])

    def test_low_stock_totals(self):
        self.ok("receive", SPOKE, "40")
        self.ok("receive", ROTOR, "4")
        self.assertEqual([r["sku"] for r in self.js("low-stock")], [SPOKE])

    def test_undo_receive(self):
        self.ok("receive", SPOKE, "50")
        self.ok("receive", SPOKE, "7")
        self.ok("undo")
        self.assertEqual(self.qty(SPOKE), 50)

    def test_nothing_to_undo(self):
        for _ in range(3):
            self.ok("undo")
        self.fails("undo")

    def test_export_csv_totals_across_locations(self):
        self.ok("receive", SPOKE, "50")
        self.ok("location", "add", DOCK)
        self.ok("transfer", SPOKE, "20", "--from", "main", "--to", DOCK)
        lines = self.ok("export", "csv").strip().splitlines()
        self.assertEqual(lines[0], "sku,name,qty,reorder_at")
        self.assertIn(f"{SPOKE},Spoke 298mm,50,40", lines)

    def test_export_csv_out_file(self):
        self.ok("receive", ROTOR, "9")
        out = os.path.join(self.tmp, "export.csv")
        self.ok("export", "csv", "--out", out)
        with open(out, encoding="utf-8") as f:
            self.assertIn(f"{ROTOR},Hex rotor 160mm,9,3", f.read())

    def test_v1_file_still_loads(self):
        self.fixture("v1_hidden.json")
        self.assertEqual(self.qty("VALVE-PRESTA"), 23)
        self.ok("undo")
        self.assertEqual(self.qty("VALVE-PRESTA"), 31)

    def test_newer_file_refused(self):
        with open(self.data, "w") as f:
            json.dump({"schema_version": 999, "events": []}, f)
        self.fails("list")

    def test_data_path_from_environment(self):
        self.ok("receive", SPOKE, "3")
        self.assertEqual(
            {r["sku"]: r["qty"] for r in json.loads(self.ok("list", "--json", env_data=True))}[SPOKE], 3
        )

    def test_list_text_output(self):
        self.ok("receive", ROTOR, "6")
        out = self.ok("list")
        self.assertIn(ROTOR, out)
        self.assertIn("6", out)
