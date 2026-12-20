"""Verification of the whole chain, starting from the genesis block."""

from .block import NO_PREVIOUS_HASH, block_hash
from .merkle import merkle_root
from .mining import REQUIRED_PREFIX

VALID = "Blockchain is valid"


def find_block_error(block, number, previous_hash):
    """Return the reason why one block is wrong, or None."""
    try:
        header = block["header"]
        if header["number"] != number:
            return "wrong block number"
        if header["previous_hash"] != previous_hash:
            return "wrong previous block hash"
        if merkle_root(block["records"]) != header["merkle_root"]:
            return "wrong Merkle root"
        if block_hash(header) != block["hash"]:
            return "wrong block hash"
        if number > 0 and not block["hash"].startswith(REQUIRED_PREFIX):
            return f"block hash does not start with {REQUIRED_PREFIX}"
    except (KeyError, TypeError, ValueError, AttributeError):
        return "damaged block data"
    return None


def verify_chain(blocks):
    """Return 'Blockchain is valid' or the first error with its block number."""
    if not blocks:
        return "Block 0: missing genesis block"
    previous_hash = NO_PREVIOUS_HASH
    for number, block in enumerate(blocks):
        error = find_block_error(block, number, previous_hash)
        if error:
            return f"Block {number}: {error}"
        previous_hash = block["hash"]
    return VALID
