import os
import tempfile
import unittest

from blockchain.block import GENESIS_MESSAGE, NO_PREVIOUS_HASH, block_hash, create_block
from blockchain.merkle import merkle_root
from blockchain.storage import StorageError, add_record, load_chain


class BlockTest(unittest.TestCase):
    def test_header_fields_and_hash(self):
        block = create_block(1, "ab" * 32, "Miner1", ["x", "y"])
        self.assertEqual(
            set(block["header"]),
            {"number", "time", "previous_hash", "merkle_root", "miner", "nonce"},
        )
        self.assertEqual(block["header"]["merkle_root"], merkle_root(["x", "y"]))
        self.assertEqual(block["hash"], block_hash(block["header"]))

    def test_every_header_field_changes_the_hash(self):
        header = create_block(1, "ab" * 32, "Miner1", ["x"])["header"]
        for field in header:
            with self.subTest(field=field):
                self.assertNotEqual(block_hash(header), block_hash({**header, field: "other"}))


class StorageTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(folder.name, "chain.json")

    def test_new_file_has_only_the_genesis_block(self):
        chain = load_chain(self.path)
        self.assertTrue(os.path.exists(self.path))
        self.assertEqual(len(chain["blocks"]), 1)
        self.assertEqual(chain["blocks"][0]["records"], [GENESIS_MESSAGE])
        self.assertEqual(chain["blocks"][0]["header"]["previous_hash"], NO_PREVIOUS_HASH)
        self.assertEqual(load_chain(self.path), chain)

    def test_waiting_records_are_saved(self):
        add_record(self.path, "  Alice -> Bob: 30 ")
        add_record(self.path, "Сәлем -> Bob: 1")
        self.assertEqual(load_chain(self.path)["waiting"], ["Alice -> Bob: 30", "Сәлем -> Bob: 1"])
        self.assertEqual(os.listdir(self.folder), ["chain.json"])

    def test_empty_record_is_refused(self):
        with self.assertRaises(ValueError):
            add_record(self.path, "   ")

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
