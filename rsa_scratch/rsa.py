"""RSA encryption from scratch. A public key is (n, e) and a private key is (n, d)."""

from .numbers import greatest_common_divisor, inverse_mod, power_mod, random_prime

KEY_BITS = 512
PUBLIC_EXPONENT = 65537


def make_keys(p, q, e):
    """Calculate both keys from two primes."""
    n = p * q
    phi = (p - 1) * (q - 1)
    d = inverse_mod(e, phi)
    return (n, e), (n, d)


def generate_keys(bits=KEY_BITS):
    """Return a new (public_key, private_key) pair."""
    while True:
        p = random_prime(bits // 2)
        q = random_prime(bits // 2)
        if p != q and greatest_common_divisor(PUBLIC_EXPONENT, (p - 1) * (q - 1)) == 1:
            return make_keys(p, q, PUBLIC_EXPONENT)


def apply_key(number, key):
    """The RSA operation: number ** exponent % n. It is the same for both keys."""
    n, exponent = key
    if not 0 <= number < n:
        raise ValueError("the number must be from 0 to n - 1")
    return power_mod(number, exponent, n)


def encrypt(message, public_key):
    """Encrypt text. Return a list of numbers, one for each part of the message."""
    # One byte less than n, and one more byte for the 1 that is put before every part.
    size = (public_key[0].bit_length() - 1) // 8 - 1
    if size < 1:
        raise ValueError("the key is too small for text")
    data = message.encode("utf-8")
    ciphertext = []
    for start in range(0, max(len(data), 1), size):
        # The byte 1 keeps zero bytes at the beginning of a part.
        part = b"\x01" + data[start:start + size]
        ciphertext.append(apply_key(int.from_bytes(part, "big"), public_key))
    return ciphertext


def decrypt(ciphertext, private_key):
    """Return the original text. A wrong key gives a ValueError."""
    data = b""
    for number in ciphertext:
        value = apply_key(number, private_key)
        part = value.to_bytes((value.bit_length() + 7) // 8, "big")
        if part[:1] != b"\x01":
            raise ValueError("wrong private key or damaged ciphertext")
        data += part[1:]
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("wrong private key or damaged ciphertext") from None
