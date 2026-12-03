import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest

from stockroom.cli import main

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


class CliTestCase(unittest.TestCase):
    """Runs the CLI in-process against a fresh data file."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.data = os.path.join(self.tmp, "stock.json")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def use_fixture(self, name):
        shutil.copy(os.path.join(FIXTURES, name), self.data)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--data", self.data, *args])
        return code, out.getvalue(), err.getvalue()

    def ok(self, *args):
        code, out, err = self.run_cli(*args)
        self.assertEqual(code, 0, f"{args} failed: {err}")
        return out

    def json(self, *args):
        return json.loads(self.ok(*args, "--json"))

    def fails(self, *args):
        code, out, err = self.run_cli(*args)
        self.assertEqual(code, 2, f"{args} should fail, got {code}: {out}")
        self.assertTrue(err.startswith("error: "), err)
        return err

    def raw(self):
        with open(self.data, encoding="utf-8") as f:
            return json.load(f)

    def qtys(self):
        return {r["sku"]: r["qty"] for r in self.json("list")}
