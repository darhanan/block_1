"""Make four attacks, each in its own copy of the blockchain file, and verify every copy.

    python3 -m examples.attacks --file pos_chain.json --wallet wallet.json

The original file is not changed. The chain needs at least one confirmed transfer.
In attacks 2-4 the attacker has private keys and signs a complete new block, so the
simple checks (hashes, Merkle root) pass and only the check of the attacked rule finds the error.
"""

import argparse
import copy

from blockchain.proof_of_stake import choose_validator, create_signed_block
from blockchain.storage import StorageError, load_chain, save_json
from blockchain.transaction import create_output, create_transaction
from blockchain.verification import replay_chain, verify_chain
from blockchain.wallet import Wallet, create_transfer


def find_transfer(blocks):
    for block in blocks:
        for transaction in block["transactions"]:
            if transaction["type"] == "transfer":
                return transaction
    raise ValueError("the chain needs a confirmed transfer")


def next_validator(blocks, state):
    return choose_validator(blocks[-1]["hash"], len(blocks), state.stakes())


def add_dishonest_block(blocks, state, wallet, transactions):
    """The correct validator signs a block without checking its transactions."""
    validator = next_validator(blocks, state)
    blocks.append(create_signed_block(blocks[-1], validator, wallet.sender_keys(validator)[1], transactions))


def changed_amount(blocks, state, wallet):
    """Somebody edits the amount of an old transfer in the file."""
    find_transfer(blocks)["outputs"][0]["amount"] += 1000


def double_spend(blocks, state, wallet):
    """The sender spends an old, already spent output again. The signature is correct."""
    old = find_transfer(blocks)
    sender = old["inputs"][0]["sender"]
    references = [(item["id"], item["output"]) for item in old["inputs"]]
    total = sum(output["amount"] for output in old["outputs"])
    outputs = [create_output(old["outputs"][0]["address"], total)]
    again = create_transaction("transfer", outputs, "double spend", references, wallet.sender_keys(sender))
    add_dishonest_block(blocks, state, wallet, [again])


def forged_signature(blocks, state, wallet):
    """A thief sends the coins of another account to himself and signs with his own key."""
    victim, thief = [address for address in state.names if state.balance(address)[0] > 0][:2]
    amount = state.balance(victim)[0]
    stolen = create_transfer(state, wallet, victim, thief, amount, "stolen")
    thief_keys = wallet.sender_keys(thief)
    references = [(item["id"], item["output"]) for item in stolen["inputs"]]
    forged = create_transaction("transfer", stolen["outputs"], "stolen", references, thief_keys)
    # The input must name the victim as the sender, but only the thief's signature is available.
    signature = forged["inputs"][0]["signature"]
    for item in stolen["inputs"]:
        item["signature"] = signature
    add_dishonest_block(blocks, state, wallet, [stolen])


def wrong_validator(blocks, state, wallet):
    """An account creates and signs a block when it is the turn of another one."""
    chosen = next_validator(blocks, state)
    other = [address for address in state.names if address != chosen][0]
    blocks.append(create_signed_block(blocks[-1], other, wallet.sender_keys(other)[1], []))


ATTACKS = [changed_amount, double_spend, forged_signature, wrong_validator]


def main():
    parser = argparse.ArgumentParser(description="Four attacks on copies of the blockchain file")
    parser.add_argument("--file", default="pos_chain.json")
    parser.add_argument("--wallet", default="wallet.json")
    arguments = parser.parse_args()
    wallet = Wallet(arguments.wallet)
    try:
        original = load_chain(arguments.file)
        state = replay_chain(original["blocks"])
        print(f"{'Original file':<18}: {verify_chain(original['blocks'])}")
        for attack in ATTACKS:
            chain = copy.deepcopy(original)
            attack(chain["blocks"], state, wallet)
            path = f"attack_{attack.__name__}.json"
            save_json(path, chain)
            name = attack.__name__.replace("_", " ").capitalize()
            print(f"{name:<18}: {verify_chain(load_chain(path)['blocks'])}")
            print(f"{'':<18}  saved in {path}")
    except (StorageError, ValueError) as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
