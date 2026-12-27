"""Create many blocks with the stakes 50, 30 and 20 and compare the shares.

    python3 -m examples.stake_experiment 100
"""

import argparse

from blockchain.address import key_to_address
from blockchain.proof_of_stake import choose_validator, create_genesis_block, create_signed_block
from blockchain.transaction import create_output, create_transaction
from blockchain.verification import add_block, replay_chain, verify_chain
from blockchain.wallet import create_faucet
from rsa_scratch import generate_keys

STAKES = {"Victor": 50, "Bob": 30, "Carol": 20}


def append_block(blocks, state, keys, transactions):
    """Create one block, check it and return the address of its validator."""
    previous = blocks[-1]
    validator = choose_validator(previous["hash"], len(blocks), state.stakes())
    block = create_signed_block(previous, validator, keys[validator][1], transactions)
    error = add_block(block, len(blocks), previous["hash"], state)
    if error:
        raise ValueError(error)
    blocks.append(block)
    return validator


def run(count):
    """Return (blocks, {name: number of created blocks})."""
    pairs = {name: generate_keys() for name in STAKES}
    addresses = {name: key_to_address(pair[0]) for name, pair in pairs.items()}
    keys = {addresses[name]: pair for name, pair in pairs.items()}
    blocks = [create_genesis_block(addresses["Victor"], "Victor")]
    state = replay_chain(blocks)

    # Two preparation blocks that are not counted: first the faucets, then the stakes.
    append_block(blocks, state, keys, [create_faucet(addresses[name], name) for name in ("Bob", "Carol")])
    stakes = []
    for name in ("Bob", "Carol"):
        reference, amount = state.outputs_of(addresses[name], locked=False)[-1]
        outputs = [create_output(addresses[name], STAKES[name], locked=True),
                   create_output(addresses[name], amount - STAKES[name])]
        stakes.append(create_transaction("stake", outputs, "", [reference], pairs[name]))
    append_block(blocks, state, keys, stakes)

    created = {name: 0 for name in STAKES}
    for _ in range(count):
        created[state.names[append_block(blocks, state, keys, [])]] += 1
    return blocks, created


def main():
    parser = argparse.ArgumentParser(description="Proof of Stake experiment")
    parser.add_argument("count", nargs="?", type=int, default=100, help="number of blocks")
    count = parser.parse_args().count
    if count < 1:
        parser.error("the number of blocks must be positive")
    blocks, created = run(count)
    print(f"Blocks created after the stakes were locked: {count}\n")
    print(f"{'Validator':<12}{'Stake':>6}{'Share of stake':>17}{'Blocks':>9}{'Share of blocks':>18}{'Difference':>13}")
    for name, stake in STAKES.items():
        expected = 100 * stake / sum(STAKES.values())
        actual = 100 * created[name] / count
        print(f"{name:<12}{stake:>6}{expected:>16.1f}%{created[name]:>9}{actual:>17.1f}%{actual - expected:>+12.1f}%")
    print(f"\nVerification of all {len(blocks)} blocks: {verify_chain(blocks)}")


if __name__ == "__main__":
    main()
