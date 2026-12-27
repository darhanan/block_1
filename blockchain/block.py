"""Blocks: a header, a body with the transactions, and the hash of the header."""

from sha256_scratch import sha256_hex

from .merkle import merkle_root
from .transaction import current_time, to_text

NO_PREVIOUS_HASH = "0" * 64
NO_VALIDATOR = "genesis"


def block_hash(header):
    """Hash of the header without the signature, because the signature is made from this hash."""
    return sha256_hex(to_text({name: value for name, value in header.items() if name != "signature"}))


def block_records(transactions):
    """The texts for the leaves of the Merkle tree: whole transactions with their signatures."""
    return [to_text(transaction) for transaction in transactions]


def create_block(number, previous_hash, validator, transactions):
    """Create a block without a signature."""
    header = {
        "number": number,
        "time": current_time(),
        "previous_hash": previous_hash,
        "merkle_root": merkle_root(block_records(transactions)),
        "validator": validator,
    }
    return {"header": header, "transactions": list(transactions), "hash": block_hash(header)}
