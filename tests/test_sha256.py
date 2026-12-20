import unittest

from sha256_scratch import count_different_bits, sha256_hex
from sha256_scratch.sha256 import pad_message, rotate_right


class Sha256Test(unittest.TestCase):
    def test_published_values(self):
        cases = {
            "": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "abc": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            # 56 bytes: the padding does not fit, so a second block is needed.
            "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq":
                "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1",
            "abcdefghbcdefghicdefghijdefghijkefghijklfghijklmghijklmn"
            "hijklmnoijklmnopjklmnopqklmnopqrlmnopqrsmnopqrstnopqrstu":
                "cf5b16a778af8380036ce59e7b0492370b249b11e8f07a51afac45037afee9d1",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(sha256_hex(text), expected)

    def test_one_million_letters_a(self):
        self.assertEqual(
            sha256_hex("a" * 1_000_000),
            "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0",
        )

    def test_text_and_bytes_give_the_same_hash(self):
        self.assertEqual(sha256_hex("Сәлем"), sha256_hex("Сәлем".encode("utf-8")))

    def test_padding_around_the_block_border(self):
        for length, blocks in [(0, 1), (55, 1), (56, 2), (63, 2), (64, 2), (119, 2), (120, 3)]:
            with self.subTest(length=length):
                padded = pad_message(b"x" * length)
                self.assertEqual(len(padded), blocks * 64)
                self.assertEqual(padded[length], 0x80)
                self.assertEqual(int(padded[-8:].hex(), 16), length * 8)

    def test_rotate_right(self):
        self.assertEqual(rotate_right(1, 1), 0x80000000)
        self.assertEqual(rotate_right(0x12345678, 8), 0x78123456)

    def test_avalanche_effect(self):
        changed = count_different_bits(sha256_hex("Alice -> Bob: 30"), sha256_hex("Alice -> Bob: 31"))
        self.assertGreater(changed, 80)
        self.assertLess(changed, 176)
        self.assertEqual(count_different_bits("00ff", "00fe"), 1)


if __name__ == "__main__":
    unittest.main()
