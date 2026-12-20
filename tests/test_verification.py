import copy
import os
import tempfile
import unittest

from blockchain.block import block_hash
from blockchain.merkle import merkle_root
from blockchain.mining import mine_block, proof_of_work
from blockchain.storage import add_record, load_chain
from blockchain.verification import VALID, verify_chain


class VerificationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "chain.json")
            for number in range(1, 5):
                add_record(path, f"Alice -> Bob: {number}")
                mine_block(path, "Miner1")
            cls.mined_blocks = load_chain(path)["blocks"]

    def setUp(self):
        self.blocks = copy.deepcopy(self.mined_blocks)

    def test_valid_chain(self):
        self.assertEqual(verify_chain(self.blocks), "Blockchain is valid")
        self.assertEqual(verify_chain(self.blocks[:1]), VALID)

    def test_changed_record(self):
        self.blocks[4]["records"][1] = "Alice -> Bob: 1000"
        self.assertEqual(verify_chain(self.blocks), "Block 4: wrong Merkle root")

    def test_changed_genesis_message(self):
        self.blocks[0]["records"][0] = "other"
        self.assertEqual(verify_chain(self.blocks), "Block 0: wrong Merkle root")

    def test_changed_header(self):
        self.blocks[2]["header"]["miner"] = "Thief"
        self.assertEqual(verify_chain(self.blocks), "Block 2: wrong block hash")

    def test_removed_block(self):
        del self.blocks[2]
        self.assertEqual(verify_chain(self.blocks), "Block 2: wrong block number")

    def test_only_the_first_error_is_reported(self):
        self.blocks[1]["records"][1] = "x"
        self.blocks[3]["records"][1] = "x"
        self.assertEqual(verify_chain(self.blocks), "Block 1: wrong Merkle root")

    def test_block_without_proof_of_work(self):
        block = self.blocks[4]
        while block["hash"].startswith("00"):
            block["header"]["nonce"] += 1
            block["hash"] = block_hash(block["header"])
        self.assertEqual(verify_chain(self.blocks), "Block 4: block hash does not start with 00")

    def test_mining_one_old_block_again_breaks_the_next_link(self):
        block = self.blocks[2]
        block["records"][1] = "Alice -> Bob: 1000"
        block["header"]["merkle_root"] = merkle_root(block["records"])
        proof_of_work(block)
        self.assertEqual(verify_chain(self.blocks), "Block 3: wrong previous block hash")

    def test_known_limit_mining_all_later_blocks_again_is_not_noticed(self):
        self.blocks[2]["records"][1] = "Alice -> Bob: 1000"
        for number in range(2, len(self.blocks)):
            block = self.blocks[number]
            block["header"]["merkle_root"] = merkle_root(block["records"])
            block["header"]["previous_hash"] = self.blocks[number - 1]["hash"]
            proof_of_work(block)
        self.assertEqual(verify_chain(self.blocks), VALID)

    def test_damaged_data_is_reported_without_a_crash(self):
        self.assertEqual(verify_chain([]), "Block 0: missing genesis block")
        for damaged in ({}, None, {**self.blocks[1], "records": []}, {**self.blocks[1], "records": [5]}):
            with self.subTest(damaged=damaged):
                self.assertEqual(
                    verify_chain([self.blocks[0], damaged]), "Block 1: damaged block data"
                )


if __name__ == "__main__":
    unittest.main()
