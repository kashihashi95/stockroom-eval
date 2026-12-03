from tests.helpers import CliTestCase


class ItemTests(CliTestCase):
    def test_add_item(self):
        self.ok("item", "add", "chain-11", "11-speed chain", "--reorder-at", "5")
        rows = self.json("list")
        self.assertEqual(rows, [{"sku": "CHAIN-11", "name": "11-speed chain", "qty": 0, "reorder_at": 5}])

    def test_sku_is_case_insensitive(self):
        self.ok("item", "add", "cable-shift", "Shift cable")
        self.fails("item", "add", "CABLE-SHIFT", "Shift cable again")

    def test_invalid_sku(self):
        self.fails("item", "add", "bad sku!", "Nope")

    def test_empty_name(self):
        self.fails("item", "add", "X1", "   ")

    def test_negative_reorder_level(self):
        self.fails("item", "add", "X1", "Thing", "--reorder-at", "-1")
