import json

from stockroom import storage
from tests.helpers import CliTestCase


class StorageTests(CliTestCase):
    def test_new_file_has_version_and_events_only(self):
        self.ok("item", "add", "X1", "Thing")
        data = self.raw()
        self.assertEqual(set(data), {"schema_version", "events"})
        self.assertEqual(data["schema_version"], storage.SCHEMA_VERSION)

    def test_v1_file_loads(self):
        self.use_fixture("v1_shop.json")
        self.assertEqual(self.qtys(), {"PAD-DISC": 6, "TUBE-700": 7})

    def test_v1_file_undo_works_per_event(self):
        self.use_fixture("v1_shop.json")
        self.ok("undo")
        self.assertEqual(self.qtys()["TUBE-700"], 10)

    def test_v1_file_is_upgraded_on_save(self):
        self.use_fixture("v1_shop.json")
        self.ok("receive", "PAD-DISC", "1")
        self.assertEqual(self.raw()["schema_version"], storage.SCHEMA_VERSION)

    def test_newer_file_is_refused(self):
        with open(self.data, "w") as f:
            json.dump({"schema_version": 99, "events": []}, f)
        err = self.fails("list")
        self.assertIn("schema version 99", err)

    def test_stock_is_not_stored(self):
        self.ok("item", "add", "X1", "Thing")
        self.ok("receive", "X1", "3")
        text = json.dumps(self.raw())
        self.assertNotIn('"stock"', text)
