import unittest

from blockchain.block import block_hash
from blockchain.proof_of_stake import (
    block_signature_is_correct, choose_validator, create_genesis_block, create_signed_block,
)
from sha256_scratch import sha256_hex
from tests.helpers import create_state


class ChooseValidatorTest(unittest.TestCase):
    STAKES = {"b": 30, "a": 50, "c": 20}

    def test_calculation_from_the_assignment(self):
        for number in range(1, 50):
            ticket = int(sha256_hex("ab" + str(number)), 16) % 100
            expected = "a" if ticket < 50 else "b" if ticket < 80 else "c"
            self.assertEqual(choose_validator("ab", number, self.STAKES), expected)

    def test_order_of_the_dictionary_does_not_matter(self):
        other_order = {"c": 20, "a": 50, "b": 30}
        for number in range(1, 50):
            self.assertEqual(
                choose_validator("ab", number, self.STAKES), choose_validator("ab", number, other_order)
            )

    def test_chance_is_proportional_to_the_stake(self):
        chosen = [choose_validator("ab", number, self.STAKES) for number in range(2000)]
        for address, stake in self.STAKES.items():
            self.assertAlmostEqual(chosen.count(address) / 2000, stake / 100, delta=0.05)


class SignedBlockTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.wallet, cls.address = create_state(cls)

    def test_genesis_block(self):
        block = create_genesis_block(self.address["Victor"], "Victor")
        self.assertNotIn("signature", block["header"])
        output = block["transactions"][0]["outputs"][0]
        self.assertEqual((output["amount"], output["locked"]), (50, True))

    def test_reward_and_signature(self):
        victor = self.address["Victor"]
        genesis = create_genesis_block(victor, "Victor")
        block = create_signed_block(genesis, victor, self.wallet.keys(victor)[1], [])
        self.assertEqual(block["transactions"][0]["outputs"], [{"address": victor, "amount": 10}])
        self.assertEqual(block["hash"], block_hash(block["header"]))
        self.assertTrue(block_signature_is_correct(block))
        block["header"]["validator"] = self.address["Bob"]
        self.assertFalse(block_signature_is_correct(block))


if __name__ == "__main__":
    unittest.main()
