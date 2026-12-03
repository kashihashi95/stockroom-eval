from tests.helpers import CliTestCase


class StockTests(CliTestCase):
    def setUp(self):
        super().setUp()
        self.ok("item", "add", "CHAIN-11", "11-speed chain", "--reorder-at", "5")
        self.ok("item", "add", "GRIP-LOCK", "Lock-on grips")

    def test_receive_and_remove(self):
        self.ok("receive", "CHAIN-11", "12")
        self.ok("remove", "chain-11", "4")
        self.assertEqual(self.qtys(), {"CHAIN-11": 8, "GRIP-LOCK": 0})

    def test_remove_more_than_stock_fails(self):
        self.ok("receive", "CHAIN-11", "2")
        err = self.fails("remove", "CHAIN-11", "3")
        self.assertIn("only 2 in stock", err)
        self.assertEqual(self.qtys()["CHAIN-11"], 2)

    def test_failed_command_does_not_touch_file(self):
        self.ok("receive", "CHAIN-11", "2")
        before = self.raw()
        self.fails("remove", "CHAIN-11", "3")
        self.fails("receive", "NOPE-1", "3")
        self.assertEqual(self.raw(), before)

    def test_quantity_must_be_positive(self):
        self.fails("receive", "CHAIN-11", "0")
        self.fails("remove", "CHAIN-11", "-2")

    def test_unknown_sku(self):
        self.fails("receive", "NOPE-1", "1")

    def test_list_text_output(self):
        self.ok("receive", "CHAIN-11", "7")
        out = self.ok("list")
        self.assertIn("CHAIN-11", out)
        self.assertIn("7", out)
