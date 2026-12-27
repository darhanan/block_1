import os
import tempfile
import unittest

from blockchain.block import block_hash, block_records, create_block
from blockchain.merkle import merkle_root
from blockchain.storage import StorageError, load_chain, save_json


class BlockTest(unittest.TestCase):
    def test_header_fields_and_hash(self):
        block = create_block(1, "ab" * 32, "validator", [{"a": 1}, {"b": 2}])
        self.assertEqual(
            set(block["header"]), {"number", "time", "previous_hash", "merkle_root", "validator"}
        )
        self.assertEqual(block["header"]["merkle_root"], merkle_root(block_records([{"a": 1}, {"b": 2}])))
        self.assertEqual(block["hash"], block_hash(block["header"]))

    def test_every_header_field_except_the_signature_changes_the_hash(self):
        header = create_block(1, "ab" * 32, "validator", [{"a": 1}])["header"]
        for field in header:
            with self.subTest(field=field):
                self.assertNotEqual(block_hash(header), block_hash({**header, field: "other"}))
        self.assertEqual(block_hash(header), block_hash({**header, "signature": "ff"}))


class StorageTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(folder.name, "chain.json")

    def test_save_and_load(self):
        chain = {"blocks": [], "waiting": [{"note": "Сәлем"}]}
        save_json(self.path, chain)
        self.assertEqual(load_chain(self.path), chain)
        self.assertEqual(os.listdir(self.folder), ["chain.json"])

    def test_missing_file(self):
        with self.assertRaises(StorageError):
            load_chain(self.path)

    def test_damaged_file_is_reported_and_not_replaced(self):
        for content in ("{broken", "[]", '{"blocks": 1, "waiting": []}'):
            with self.subTest(content=content):
                with open(self.path, "w", encoding="utf-8") as file:
                    file.write(content)
                with self.assertRaises(StorageError):
                    load_chain(self.path)
                with open(self.path, encoding="utf-8") as file:
                    self.assertEqual(file.read(), content)


if __name__ == "__main__":
    unittest.main()
