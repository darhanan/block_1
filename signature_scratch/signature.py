"""Digital signature: the RSA private-key operation on the hash of a message."""

from rsa_scratch import apply_key
from sha256_scratch import sha256_hex


def hash_number(message):
    """The hash has 256 bits and n has 512 bits, so the number is always smaller than n."""
    return int(sha256_hex(message), 16)


def sign(message, private_key):
    """Return the signature as a number."""
    return apply_key(hash_number(message), private_key)


def verify(message, signature, public_key):
    """Return True if the signature was made for this message by the owner of the public key."""
    if type(signature) is not int or not 0 <= signature < public_key[0]:
        return False
    return apply_key(signature, public_key) == hash_number(message)
