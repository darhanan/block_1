"""Proof of Stake: the stakes choose the validator, and the validator signs the block."""

from sha256_scratch import sha256_hex
from signature_scratch import sign, verify

from .address import address_to_key
from .block import NO_PREVIOUS_HASH, NO_VALIDATOR, create_block
from .transaction import create_output, create_transaction
from .utxo import REWARD, START_STAKE


def choose_validator(previous_hash, number, stakes):
    """Return the address that must create this block. Everyone gets the same answer."""
    seed = int(sha256_hex(previous_hash + str(number)), 16)
    ticket = seed % sum(stakes.values())
    running_total = 0
    for address in sorted(stakes):
        running_total += stakes[address]
        if running_total > ticket:
            return address


def create_genesis_block(address, name):
    """The first block gives the starting validator its locked coins. It has no signature."""
    output = create_output(address, START_STAKE, locked=True)
    genesis = create_transaction("genesis", [output], note=name)
    return create_block(0, NO_PREVIOUS_HASH, NO_VALIDATOR, [genesis])


def create_signed_block(previous, validator, private_key, transactions):
    """Put the reward and the transactions into the next block and sign its hash."""
    number = previous["header"]["number"] + 1
    # The block number makes the ids of two rewards of the same validator different.
    reward = create_transaction("reward", [create_output(validator, REWARD)], note=f"block {number}")
    block = create_block(number, previous["hash"], validator, [reward] + transactions)
    block["header"]["signature"] = f"{sign(block['hash'], private_key):x}"
    return block


def block_signature_is_correct(block):
    header = block["header"]
    return verify(block["hash"], int(header["signature"], 16), address_to_key(header["validator"]))
