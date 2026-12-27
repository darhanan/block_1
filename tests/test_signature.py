import unittest

from rsa_scratch import generate_keys
from signature_scratch import sign, verify


class SignatureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public, cls.private = generate_keys()
        cls.other_public, cls.other_private = generate_keys()
        cls.signature = sign("Alice pays Bob 30", cls.private)

    def test_valid_signature(self):
        self.assertTrue(verify("Alice pays Bob 30", self.signature, self.public))

    def test_changed_message(self):
        self.assertFalse(verify("Alice pays Bob 31", self.signature, self.public))

    def test_wrong_public_key(self):
        self.assertFalse(verify("Alice pays Bob 30", self.signature, self.other_public))

    def test_signature_that_is_not_a_correct_number(self):
        for wrong in (0, -1, self.signature + 1, self.signature + self.public[0], None, "text"):
            with self.subTest(wrong=wrong):
                self.assertFalse(verify("Alice pays Bob 30", wrong, self.public))


if __name__ == "__main__":
    unittest.main()
