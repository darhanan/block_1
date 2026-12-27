import unittest

from rsa_scratch import apply_key, decrypt, encrypt, generate_keys, make_keys
from rsa_scratch.numbers import greatest_common_divisor, inverse_mod, is_probable_prime, power_mod


class NumbersTest(unittest.TestCase):
    def test_power_mod(self):
        for base in range(6):
            for exponent in range(8):
                for modulus in range(1, 9):
                    self.assertEqual(power_mod(base, exponent, modulus), base ** exponent % modulus)

    def test_euclid(self):
        self.assertEqual(greatest_common_divisor(48, 36), 12)
        self.assertEqual(greatest_common_divisor(17, 3120), 1)
        self.assertEqual(inverse_mod(17, 3120), 2753)
        with self.assertRaises(ValueError):
            inverse_mod(6, 9)

    def test_small_primes(self):
        primes = [n for n in range(2000) if n > 1 and all(n % d for d in range(2, n))]
        self.assertEqual([n for n in range(2000) if is_probable_prime(n)], primes)

    def test_large_numbers(self):
        self.assertTrue(is_probable_prime(2 ** 127 - 1))
        self.assertFalse(is_probable_prime((2 ** 127 - 1) * (2 ** 89 - 1)))
        # A Carmichael number without small factors: it deceives the simpler Fermat check.
        self.assertFalse(is_probable_prime(211 * 421 * 631))


class RsaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public, cls.private = generate_keys()
        cls.other_public, cls.other_private = generate_keys()

    def test_example_from_the_assignment(self):
        public, private = make_keys(61, 53, 17)
        self.assertEqual((public, private), ((3233, 17), (3233, 2753)))
        self.assertEqual(apply_key(65, public), 2790)
        self.assertEqual(apply_key(2790, private), 65)

    def test_key_size_and_new_pair_every_time(self):
        self.assertEqual(self.public[0].bit_length(), 512)
        self.assertNotEqual(self.public, self.other_public)

    def test_encrypt_and_decrypt(self):
        for message in ("Hello", "", "\0\0zero bytes first", "Сәлем, әлем! 🙂", "long text " * 50):
            with self.subTest(message=message[:20]):
                self.assertEqual(decrypt(encrypt(message, self.public), self.private), message)

    def test_long_text_is_split_into_parts_smaller_than_n(self):
        ciphertext = encrypt("a" * 200, self.public)
        self.assertEqual(len(ciphertext), 4)
        self.assertTrue(all(number < self.public[0] for number in ciphertext))

    def test_wrong_key_does_not_decrypt(self):
        # The wrong n can also be smaller than the ciphertext. Both cases give a ValueError.
        with self.assertRaises(ValueError):
            decrypt(encrypt("secret", self.public), self.other_private)


if __name__ == "__main__":
    unittest.main()
