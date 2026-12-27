"""The wallet and all rejection rules of Task 4."""

import copy
import unittest

from blockchain.transaction import create_output, create_transaction, transaction_id
from blockchain.utxo import check_transaction
from blockchain.wallet import create_faucet, create_stake, create_transfer, create_unstake
from tests.helpers import create_state


class TransactionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first_state, cls.wallet, cls.address = create_state(cls)

    def setUp(self):
        self.state = self.first_state.copy()
        self.alice, self.bob = self.address["Alice"], self.address["Bob"]

    def balance(self, name):
        return self.state.balance(self.address[name])

    def transfer(self, amount=30, note="for lunch"):
        return create_transfer(self.state, self.wallet, self.alice, self.bob, amount, note)

    def custom(self, kind, outputs, sender="Alice", references=None):
        """A transaction with a correct signature and any content."""
        references = references or [self.state.outputs_of(self.address[sender], locked=False)[0][0]]
        return create_transaction(kind, outputs, "", references, self.wallet.keys(self.address[sender]))

    def apply(self, transaction):
        self.assertIsNone(check_transaction(transaction, self.state))
        self.state.apply(transaction)

    def assertRejected(self, transaction, reason):
        self.assertIn(reason, check_transaction(transaction, self.state) or "accepted")

    # ---------- correct transactions ----------

    def test_transfer_with_change(self):
        transaction = self.transfer()
        self.assertEqual([output["amount"] for output in transaction["outputs"]], [30, 70])
        self.apply(transaction)
        self.assertEqual((self.balance("Alice"), self.balance("Bob")), ((70, 0), (130, 0)))

    def test_transfer_with_two_inputs(self):
        self.apply(create_transfer(self.state, self.wallet, self.bob, self.alice, 40))
        transaction = self.transfer(110)
        self.assertEqual(len(transaction["inputs"]), 2)
        self.assertEqual([output["amount"] for output in transaction["outputs"]], [110, 30])
        self.apply(transaction)

    def test_exact_amount_has_no_change(self):
        self.assertEqual(len(self.transfer(100)["outputs"]), 1)

    def test_stake_and_unstake(self):
        self.apply(create_stake(self.state, self.wallet, self.bob, 60))
        self.assertEqual(self.balance("Bob"), (40, 60))
        reference = self.state.outputs_of(self.bob, locked=True)[0][0]
        self.apply(create_unstake(self.state, self.wallet, self.bob, reference))
        self.assertEqual(self.balance("Bob"), (100, 0))

    # ---------- the eight rules ----------

    def test_1_input_does_not_exist(self):
        outputs = [create_output(self.bob, 100)]
        self.assertRejected(self.custom("transfer", outputs, references=[("ab" * 32, 0)]), "does not exist")

    def test_1_and_2_input_is_already_spent(self):
        first, second = self.transfer(30), self.transfer(40)  # both use the same output
        self.apply(first)
        self.assertRejected(second, "already spent")

    def test_2_same_output_twice_in_one_transaction(self):
        reference = self.state.outputs_of(self.alice, locked=False)[0][0]
        outputs = [create_output(self.bob, 200)]
        self.assertRejected(self.custom("transfer", outputs, references=[reference] * 2), "used twice")

    def test_3_input_of_another_account(self):
        reference = self.state.outputs_of(self.bob, locked=False)[0][0]
        outputs = [create_output(self.alice, 100)]
        self.assertRejected(self.custom("transfer", outputs, references=[reference]), "does not belong")

    def test_4_every_signed_field_is_protected(self):
        changes = {
            "receiver": lambda t: t["outputs"][0].update(address=self.address["Carol"]),
            "amounts": lambda t: (t["outputs"][0].update(amount=31), t["outputs"][1].update(amount=69)),
            "note": lambda t: t.update(note="other"),
            "type": lambda t: t.update(type="stake"),
            "time": lambda t: t.update(timestamp="2000-01-01 00:00:00 UTC"),
            "signature": lambda t: t["inputs"][0].update(signature="ab"),
        }
        for name, change in changes.items():
            with self.subTest(name=name):
                transaction = copy.deepcopy(self.transfer())
                change(transaction)
                if name != "signature":
                    self.assertRejected(transaction, "wrong transaction id")
                transaction["id"] = transaction_id(transaction)
                self.assertRejected(transaction, "wrong signature")

    def test_5_amounts(self):
        for amount in (0, -5, 1.5, 10.0, "10", True, None):
            with self.subTest(amount=amount):
                outputs = [create_output(self.bob, amount), create_output(self.alice, 90)]
                self.assertRejected(self.custom("transfer", outputs), "not a positive whole number")
        for amount in (0, -5):
            with self.assertRaises(ValueError):
                self.transfer(amount)

    def test_6_sums(self):
        for amount in (99, 101):
            with self.subTest(amount=amount):
                self.assertRejected(self.custom("transfer", [create_output(self.bob, amount)]), "sum of inputs")

    def test_7_locked_coins_cannot_be_spent(self):
        self.apply(create_stake(self.state, self.wallet, self.alice, 60))
        locked = self.state.outputs_of(self.alice, locked=True)[0][0]
        transfer = self.custom("transfer", [create_output(self.bob, 60)], references=[locked])
        stake = self.custom("stake", [create_output(self.alice, 60, locked=True)], references=[locked])
        self.assertRejected(transfer, "cannot spend locked coins")
        self.assertRejected(stake, "cannot spend locked coins")
        with self.assertRaisesRegex(ValueError, "40 available, 60 locked"):
            self.transfer(100)

    def test_8_last_locked_coins_cannot_be_unlocked(self):
        victor = self.address["Victor"]
        reference = self.state.outputs_of(victor, locked=True)[0][0]
        unstake = create_unstake(self.state, self.wallet, victor, reference)
        self.assertRejected(unstake, "nobody would have locked coins")
        self.apply(create_stake(self.state, self.wallet, self.alice, 1))
        self.apply(unstake)

    # ---------- other rules ----------

    def test_types_cannot_be_mixed(self):
        cases = [
            ("transfer", [create_output(self.bob, 100, locked=True)]),
            ("stake", [create_output(self.alice, 100)]),
            ("stake", [create_output(self.bob, 100, locked=True)]),
            ("unstake", [create_output(self.alice, 100)]),
            ("gift", [create_output(self.bob, 100)]),
        ]
        for kind, outputs in cases:
            with self.subTest(kind=kind):
                self.assertIsNotNone(check_transaction(self.custom(kind, outputs), self.state))

    def test_receiver_without_an_account(self):
        self.assertRejected(self.custom("transfer", [create_output("abc", 100)]), "no account")

    def test_faucet_rules(self):
        self.assertRejected(create_faucet(self.alice, "Alice2"), "already received")
        self.assertRejected(create_faucet("abc", "Dan"), "damaged")
        address = self.wallet.create_account("Dan")
        self.assertRejected(create_faucet(address, "Bob"), "already used")
        big = create_transaction("faucet", [create_output(address, 101)], "Dan")
        self.assertRejected(big, "one output of 100 coins")

    def test_damaged_data(self):
        for damaged in (None, {}, [], {**self.transfer(), "inputs": 5}, {**self.transfer(), "more": 1}):
            with self.subTest(damaged=str(damaged)[:30]):
                self.assertRejected(damaged, "damaged")


class WalletTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state, cls.wallet, cls.address = create_state(cls)

    def test_address_is_the_public_key(self):
        public, _ = self.wallet.keys(self.address["Alice"])
        self.assertEqual(self.address["Alice"], f"{public[1]:x}:{public[0]:x}")

    def test_same_name_gives_the_same_key(self):
        self.assertEqual(self.wallet.create_account("Alice"), self.address["Alice"])

    def test_transfer_needs_the_private_key(self):
        class EmptyWallet(type(self.wallet)):
            def accounts(self):
                return {}

        with self.assertRaisesRegex(ValueError, "does not have the private key"):
            create_transfer(self.state, EmptyWallet(""), self.address["Alice"], self.address["Bob"], 1)


if __name__ == "__main__":
    unittest.main()
