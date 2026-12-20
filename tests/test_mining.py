import os
import tempfile
import unittest

from blockchain.block import block_hash
from blockchain.merkle import merkle_root
from blockchain.mining import mine_block
from blockchain.storage import add_record, load_chain


class MiningTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "chain.json")

    def test_block_has_reward_first_and_then_the_waiting_records(self):
        add_record(self.path, "Alice -> Bob: 30")
        add_record(self.path, "Bob -> Carol: 10")
        block = mine_block(self.path, "Miner1")
        self.assertEqual(
            block["records"], ["reward -> Miner1: 50", "Alice -> Bob: 30", "Bob -> Carol: 10"]
        )
        self.assertEqual(block["header"]["merkle_root"], merkle_root(block["records"]))
        chain = load_chain(self.path)
        self.assertEqual(chain["blocks"][-1], block)
        self.assertEqual(chain["waiting"], [])

    def test_block_without_waiting_records_has_only_the_reward(self):
        self.assertEqual(mine_block(self.path, "Miner2")["records"], ["reward -> Miner2: 50"])

    def test_blocks_are_linked(self):
        for miner in ("Miner1", "Miner2", "Miner1"):
            mine_block(self.path, miner)
        blocks = load_chain(self.path)["blocks"]
        self.assertEqual([block["header"]["number"] for block in blocks], [0, 1, 2, 3])
        for previous, block in zip(blocks, blocks[1:]):
            self.assertEqual(block["header"]["previous_hash"], previous["hash"])

    def test_nonce_is_the_first_number_that_works(self):
        block = mine_block(self.path, "Miner1")
        header = block["header"]
        self.assertTrue(block["hash"].startswith("00"))
        self.assertEqual(block["hash"], block_hash(header))
        for nonce in range(header["nonce"]):
            self.assertFalse(block_hash({**header, "nonce": nonce}).startswith("00"))


if __name__ == "__main__":
    unittest.main()
