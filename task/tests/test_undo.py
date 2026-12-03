from tests.helpers import CliTestCase


class UndoTests(CliTestCase):
    def setUp(self):
        super().setUp()
        self.ok("item", "add", "CHAIN-11", "11-speed chain")

    def test_undo_receive(self):
        self.ok("receive", "CHAIN-11", "6")
        self.ok("receive", "CHAIN-11", "2")
        self.ok("undo")
        self.assertEqual(self.qtys()["CHAIN-11"], 6)

    def test_undo_twice(self):
        self.ok("receive", "CHAIN-11", "6")
        self.ok("remove", "CHAIN-11", "1")
        self.ok("undo")
        self.ok("undo")
        self.assertEqual(self.qtys()["CHAIN-11"], 0)

    def test_undo_is_appended_not_deleted(self):
        self.ok("receive", "CHAIN-11", "6")
        before = len(self.raw()["events"])
        self.ok("undo")
        events = self.raw()["events"]
        self.assertEqual(len(events), before + 1)
        self.assertEqual(events[-1]["type"], "undone")

    def test_nothing_to_undo(self):
        self.ok("undo")  # undoes the item add
        self.fails("undo")

    def test_undo_restores_stock_after_remove(self):
        self.ok("receive", "CHAIN-11", "5")
        self.ok("remove", "CHAIN-11", "5")
        self.ok("undo")
        self.assertEqual(self.qtys()["CHAIN-11"], 5)

    def test_undo_walks_back_to_empty(self):
        self.ok("receive", "CHAIN-11", "1")
        self.ok("item", "add", "X2", "Other")
        self.ok("undo")
        self.ok("undo")  # receive
        self.ok("undo")  # item add CHAIN-11 (nothing uses it now)
        self.assertEqual(self.json("list"), [])
