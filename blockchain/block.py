"""Blocks: a header, a body with the records, and the hash of the header."""

import json
from datetime import datetime, timezone

from sha256_scratch import sha256_hex

from .merkle import merkle_root

NO_PREVIOUS_HASH = "0" * 64
GENESIS_MESSAGE = "Genesis: my first blockchain, Assignment 1"


def current_time():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def block_hash(header):
    """Hash of the header. Sorted JSON gives the same text for the same values."""
    return sha256_hex(json.dumps(header, sort_keys=True))


def create_block(number, previous_hash, miner, records):
    """Create a block whose mining number is still 0."""
    header = {
        "number": number,
        "time": current_time(),
        "previous_hash": previous_hash,
        "merkle_root": merkle_root(records),
        "miner": miner,
        "nonce": 0,
    }
    return {"header": header, "records": list(records), "hash": block_hash(header)}


def create_genesis_block():
    return create_block(0, NO_PREVIOUS_HASH, "genesis", [GENESIS_MESSAGE])
