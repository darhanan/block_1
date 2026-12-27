import copy
import os
import tempfile
import unittest

from blockchain import ledger
from blockchain.block import block_hash, block_records
from blockchain.merkle import merkle_root
from blockchain.proof_of_stake import create_signed_block
from blockchain.storage import load_chain, save_json
from blockchain.transaction import create_output, create_transaction
from blockchain.verification import VALID, replay_chain, verify_chain
from blockchain.wallet import Wallet, create_faucet, create_stake, create_transfer
from examples import attacks


class ChainTest(unittest.TestCase):
    """Block 1: faucets. Block 2: Alice -> Bob: 30. Block 3: Bob stakes 50."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = folder.name
        cls.path = os.path.join(folder.name, "chain.json")
        cls.wallet = Wallet(os.path.join(folder.name, "wallet.json"))
        ledger.start_chain(cls.path, cls.wallet, "Victor")
        cls.alice = ledger.create_account(cls.path, cls.wallet, "Alice")
        cls.bob = ledger.create_account(cls.path, cls.wallet, "Bob")
        ledger.create_next_block(cls.path, cls.wallet)
        state = ledger.load_states(cls.path)[2]
        ledger.submit(cls.path, create_transfer(state, cls.wallet, cls.alice, cls.bob, 30))
        ledger.create_next_block(cls.path, cls.wallet)
        state = ledger.load_states(cls.path)[2]
        ledger.submit(cls.path, create_stake(state, cls.wallet, cls.bob, 50))
        ledger.create_next_block(cls.path, cls.wallet)
        cls.original = load_chain(cls.path)
        cls.state = replay_chain(cls.original["blocks"])

    def setUp(self):
        self.blocks = copy.deepcopy(self.original["blocks"])

    def copy_of_file(self):
        path = os.path.join(self.folder, f"{self.id()}.json")
        save_json(path, self.original)
        return path


class VerificationTest(ChainTest):
    def test_valid_chain_and_balances(self):
        self.assertEqual(verify_chain(self.blocks), "Blockchain is valid")
        balances = {name: self.state.balance(address) for address, name in self.state.names.items()}
        self.assertEqual(balances, {"Victor": (30, 50), "Alice": (70, 0), "Bob": (80, 50)})
        self.assertEqual(self.state.total_coins(), 50 + 100 * 2 + 10 * 3)

    def test_checks_from_assignment_1(self):
        self.blocks[2]["transactions"][1]["note"] = "x"
        self.assertEqual(verify_chain(self.blocks), "Block 2: wrong Merkle root")
        self.blocks[1]["header"]["time"] = "x"
        self.assertEqual(verify_chain(self.blocks), "Block 1: wrong block hash")
        self.assertEqual(verify_chain(self.blocks[:1] + self.blocks[2:]), "Block 1: wrong block number")
        self.assertEqual(verify_chain([]), "Block 0: missing genesis block")

    def test_four_attacks(self):
        expected = {
            attacks.changed_amount: "Block 2: wrong Merkle root",
            attacks.double_spend: "Block 4: .*already spent",
            attacks.forged_signature: "Block 4: .*wrong signature",
            attacks.wrong_validator: "Block 4: wrong validator",
        }
        for attack, reason in expected.items():
            with self.subTest(attack=attack.__name__):
                blocks = copy.deepcopy(self.blocks)
                attack(blocks, self.state, self.wallet)
                self.assertRegex(verify_chain(blocks), reason)

    def test_wrong_block_signature(self):
        self.blocks[3]["header"]["signature"] = self.blocks[2]["header"]["signature"]
        self.assertEqual(verify_chain(self.blocks), "Block 3: wrong block signature")
        del self.blocks[3]["header"]["signature"]
        self.assertEqual(verify_chain(self.blocks), "Block 3: damaged block data")

    def add_dishonest_block(self, transactions):
        attacks.add_dishonest_block(self.blocks, self.state, self.wallet, transactions)

    def test_second_reward_and_second_faucet(self):
        reward = create_transaction("reward", [create_output(self.alice, 10)], "more")
        self.add_dishonest_block([reward])
        self.assertEqual(verify_chain(self.blocks), "Block 4: the block must have one reward for its validator")
        self.blocks.pop()
        self.add_dishonest_block([create_faucet(self.alice, "Alice2")])
        self.assertRegex(verify_chain(self.blocks), "Block 4: .*already received its starting coins")

    def test_repeated_last_transaction_is_noticed(self):
        """The Merkle root is the same (a known limit of Assignment 1), but the rules find the copy."""
        self.add_dishonest_block([create_faucet(self.wallet.create_account("Dan"), "Dan"),
                                  create_faucet(self.wallet.create_account("Eve"), "Eve")])
        block = self.blocks[4]
        self.assertEqual(verify_chain(self.blocks), VALID)
        block["transactions"].append(block["transactions"][-1])
        self.assertEqual(merkle_root(block_records(block["transactions"])), block["header"]["merkle_root"])
        self.assertRegex(verify_chain(self.blocks), "Block 4: .*already received")

    def test_stakes_from_before_the_block_are_used(self):
        """Block 3 locks the coins of Bob, so Bob could not be the validator of block 3."""
        self.blocks.pop()
        keys = self.wallet.keys(self.bob)
        stake = self.original["blocks"][3]["transactions"][1]
        self.blocks.append(create_signed_block(self.blocks[-1], self.bob, keys[1], [stake]))
        self.assertEqual(verify_chain(self.blocks), "Block 3: wrong validator, it was the turn of Victor")

    def test_damaged_blocks_do_not_stop_the_program(self):
        for damaged in ({}, None, {**self.blocks[1], "transactions": []}, {**self.blocks[1], "transactions": [5]}):
            with self.subTest(damaged=str(damaged)[:30]):
                self.assertRegex(verify_chain([self.blocks[0], damaged]), "Block 1: (damaged|wrong)")

    def test_genesis_with_more_coins(self):
        genesis = self.blocks[0]
        output = create_output(self.alice, 5000, locked=True)
        genesis["transactions"] = [create_transaction("genesis", [output], "Alice")]
        genesis["header"]["merkle_root"] = merkle_root(block_records(genesis["transactions"]))
        genesis["hash"] = block_hash(genesis["header"])
        self.assertRegex(verify_chain(self.blocks), "Block 0: .*one output of 50 coins")


class LedgerTest(ChainTest):
    def test_two_waiting_transactions_with_the_same_output(self):
        path = self.copy_of_file()
        first = create_transfer(self.state, self.wallet, self.alice, self.bob, 10)
        second = create_transfer(self.state, self.wallet, self.alice, self.bob, 20)
        ledger.submit(path, first)
        with self.assertRaisesRegex(ValueError, "already spent"):
            ledger.submit(path, second)
        self.assertEqual(load_chain(path)["waiting"], [first])

    def test_user_cannot_send_program_transactions(self):
        path = self.copy_of_file()
        for kind in ("faucet", "reward", "genesis"):
            with self.assertRaisesRegex(ValueError, "only by the program"):
                ledger.submit(path, create_transaction(kind, [create_output(self.alice, 10)]))

    def test_wrong_waiting_transaction_does_not_enter_a_block(self):
        path = self.copy_of_file()
        chain = load_chain(path)
        transfer = create_transfer(self.state, self.wallet, self.alice, self.bob, 10)
        transfer["outputs"][0]["amount"] = 60
        chain["waiting"] = [transfer, create_transaction("reward", [create_output(self.alice, 10)])]
        save_json(path, chain)
        block, wrong = ledger.create_next_block(path, self.wallet)
        self.assertEqual((len(block["transactions"]), len(wrong)), (1, 2))
        self.assertEqual(verify_chain(load_chain(path)["blocks"]), VALID)

    def test_validator_key_in_another_wallet(self):
        path = self.copy_of_file()
        with self.assertRaisesRegex(ValueError, r"it is the turn of (Victor|Bob) \("):
            ledger.create_next_block(path, Wallet(os.path.join(self.folder, "empty.json")))
        self.assertEqual(load_chain(path), self.original)

    def test_used_name_is_refused(self):
        with self.assertRaisesRegex(ValueError, "already used"):
            ledger.create_account(self.copy_of_file(), self.wallet, " Alice ")

    def test_no_private_key_in_the_blockchain_file(self):
        with open(self.path, encoding="utf-8") as file:
            text = file.read()
        for account in self.wallet.accounts().values():
            self.assertNotIn(account["private"], text)


if __name__ == "__main__":
    unittest.main()
