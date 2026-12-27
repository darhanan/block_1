"""Verification of the whole chain: repeat every transaction from the genesis block."""

from .block import NO_PREVIOUS_HASH, block_hash, block_records
from .merkle import merkle_root
from .proof_of_stake import block_signature_is_correct, choose_validator
from .utxo import FAUCET, REWARD, START_STAKE, State, check_transaction

VALID = "Blockchain is valid"


class ChainError(ValueError):
    """The first error in the chain, with its block number."""


def find_block_error(block, number, previous_hash):
    """The checks from Assignment 1: number, previous hash, Merkle root and block hash."""
    header = block["header"]
    if header["number"] != number:
        return "wrong block number"
    if header["previous_hash"] != previous_hash:
        return "wrong previous block hash"
    if merkle_root(block_records(block["transactions"])) != header["merkle_root"]:
        return "wrong Merkle root"
    if block_hash(header) != block["hash"]:
        return "wrong block hash"
    return None


def find_validator_error(block, number, previous_hash, state):
    """Check who created the block. state contains the stakes from before this block."""
    if number == 0:
        return None
    validator = choose_validator(previous_hash, number, state.stakes())
    if block["header"]["validator"] != validator:
        return f"wrong validator, it was the turn of {state.names[validator]}"
    if not block_signature_is_correct(block):
        return "wrong block signature"
    return None


def find_program_transaction_error(block, number):
    """One genesis transaction in block 0; one reward for the validator, in first place, in other blocks."""
    kinds = [transaction["type"] for transaction in block["transactions"]]
    if number == 0:
        return None if kinds == ["genesis"] else "the first block must have one genesis transaction"
    if "genesis" in kinds:
        return "a genesis transaction is allowed only in the first block"
    receiver = block["transactions"][0]["outputs"][0]["address"]
    if kinds[0] != "reward" or kinds.count("reward") != 1 or receiver != block["header"]["validator"]:
        return "the block must have one reward for its validator"
    return None


def add_block(block, number, previous_hash, state):
    """Check one block and apply its transactions to the state. Return the first error or None."""
    try:
        error = (
            find_block_error(block, number, previous_hash)
            or find_validator_error(block, number, previous_hash, state)
            or find_program_transaction_error(block, number)
        )
        if error:
            return error
        for transaction in block["transactions"]:
            error = check_transaction(transaction, state)
            if error:
                return f"transaction {transaction['id'][:8]}: {error}"
            state.apply(transaction)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return "damaged block data"
    accounts = len(state.names) - 1  # the starting validator has no faucet coins
    if state.total_coins() != START_STAKE + FAUCET * accounts + REWARD * number:
        return "wrong total number of coins"
    return None


def replay_chain(blocks):
    """Start with an empty state, check every block and return the final state."""
    if not blocks:
        raise ChainError("Block 0: missing genesis block")
    state = State()
    previous_hash = NO_PREVIOUS_HASH
    for number, block in enumerate(blocks):
        error = add_block(block, number, previous_hash, state)
        if error:
            raise ChainError(f"Block {number}: {error}")
        previous_hash = block["hash"]
    return state


def verify_chain(blocks):
    """Return 'Blockchain is valid' or the first error with its block number."""
    try:
        replay_chain(blocks)
    except ChainError as error:
        return str(error)
    return VALID
