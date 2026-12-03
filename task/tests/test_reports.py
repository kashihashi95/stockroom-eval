import os

from tests.helpers import CliTestCase


class ReportTests(CliTestCase):
    def setUp(self):
        super().setUp()
        self.ok("item", "add", "CHAIN-11", "11-speed chain", "--reorder-at", "5")
        self.ok("item", "add", "CHAIN-12", "12-speed chain", "--reorder-at", "3")
        self.ok("item", "add", "GRIP-LOCK", "Lock-on grips")
        self.ok("receive", "CHAIN-11", "5")
        self.ok("receive", "CHAIN-12", "9")

    def test_search(self):
        skus = [r["sku"] for r in self.json("search", "chain")]
        self.assertEqual(skus, ["CHAIN-11", "CHAIN-12"])

    def test_search_by_name(self):
        skus = [r["sku"] for r in self.json("search", "LOCK-ON")]
        self.assertEqual(skus, ["GRIP-LOCK"])

    def test_low_stock_at_or_below_level(self):
        skus = [r["sku"] for r in self.json("low-stock")]
        self.assertEqual(skus, ["CHAIN-11"])

    def test_reorder_zero_is_never_low(self):
        skus = [r["sku"] for r in self.json("low-stock")]
        self.assertNotIn("GRIP-LOCK", skus)

    def test_export_csv_stdout(self):
        out = self.ok("export", "csv")
        lines = out.strip().splitlines()
        self.assertEqual(lines[0], "sku,name,qty,reorder_at")
        self.assertIn("CHAIN-12,12-speed chain,9,3", lines)

    def test_export_csv_file(self):
        path = os.path.join(self.tmp, "out.csv")
        self.ok("export", "csv", "--out", path)
        with open(path, encoding="utf-8") as f:
            self.assertIn("CHAIN-11,11-speed chain,5,5", f.read())

    def test_json_keys(self):
        row = self.json("list")[0]
        self.assertEqual(set(row), {"sku", "name", "qty", "reorder_at"})
