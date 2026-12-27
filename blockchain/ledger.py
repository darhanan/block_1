"""Operations on the shared file. Each one reads the file again and checks the whole chain."""

import os

from .address import short_address
from .proof_of_stake import choose_validator, create_genesis_block, create_signed_block
from .storage import load_chain, save_json
from .utxo import PROGRAM_TYPES, check_transaction
from .verification import replay_chain
from .wallet import create_faucet


def start_chain(path, wallet, validator_name):
    """Create the file with the genesis block if it does not exist."""
    if not os.path.exists(path):
        address = wallet.create_account(validator_name)
        save_json(path, {"blocks": [create_genesis_block(address, validator_name)], "waiting": []})


def split_waiting(waiting, confirmed):
    """Apply the waiting transactions in order.

    Return the state after them, the correct ones, and the wrong ones with their reasons.
    """
    state, correct, wrong = confirmed.copy(), [], []
    for transaction in waiting:
        reason = check_transaction(transaction, state)
        if reason is None and transaction["type"] in ("genesis", "reward"):
            reason = "this type is created only together with a block"
        if reason:
            wrong.append((transaction, reason))
        else:
            state.apply(transaction)
            correct.append(transaction)
    return state, correct, wrong


def load_states(path):
    """Return the file, the state of the blocks, and the state with the waiting transactions."""
    chain = load_chain(path)
    confirmed = replay_chain(chain["blocks"])
    return chain, confirmed, split_waiting(chain["waiting"], confirmed)[0]


def add_waiting(path, transaction):
    """Check a transaction and only then put it on the waiting list."""
    chain, _, state = load_states(path)
    reason = check_transaction(transaction, state)
    if reason:
        raise ValueError(reason)
    chain["waiting"].append(transaction)
    save_json(path, chain)


def submit(path, transaction):
    """Accept a transaction from a user."""
    if transaction.get("type") in PROGRAM_TYPES:
        raise ValueError(f"a {transaction['type']} transaction is created only by the program")
    add_waiting(path, transaction)


def create_account(path, wallet, name):
    """Save a new key pair in the wallet and put its faucet transaction on the waiting list."""
    name = name.strip()
    if not name:
        raise ValueError("the account name is empty")
    if name in load_states(path)[2].names.values():
        raise ValueError("this name is already used")
    address = wallet.create_account(name)
    add_waiting(path, create_faucet(address, name))
    return address


def create_next_block(path, wallet):
    """Create the next block. Return it with the list of the wrong waiting transactions."""
    chain = load_chain(path)
    state = replay_chain(chain["blocks"])
    previous = chain["blocks"][-1]
    number = previous["header"]["number"] + 1
    validator = choose_validator(previous["hash"], number, state.stakes())
    keys = wallet.keys(validator)
    if keys is None:
        raise ValueError(
            f"it is the turn of {state.names[validator]} ({short_address(validator)}), "
            "and this wallet does not have the key"
        )
    _, correct, wrong = split_waiting(chain["waiting"], state)
    block = create_signed_block(previous, validator, keys[1], correct)
    chain["blocks"].append(block)
    chain["waiting"] = []
    save_json(path, chain)
    return block, wrong
