"""A ready state for the tests: Victor has 50 locked coins, Alice, Bob and Carol have 100 coins."""

import os
import tempfile

from blockchain.proof_of_stake import create_genesis_block
from blockchain.utxo import State, check_transaction
from blockchain.wallet import Wallet, create_faucet


def create_state(test):
    """Return (state, wallet, {name: address}). The wallet file is deleted after the test."""
    folder = tempfile.TemporaryDirectory()
    test.addClassCleanup(folder.cleanup)
    wallet = Wallet(os.path.join(folder.name, "wallet.json"))
    addresses = {name: wallet.create_account(name) for name in ("Victor", "Alice", "Bob", "Carol")}
    state = State()
    state.apply(create_genesis_block(addresses["Victor"], "Victor")["transactions"][0])
    for name in ("Alice", "Bob", "Carol"):
        faucet = create_faucet(addresses[name], name)
        assert check_transaction(faucet, state) is None
        state.apply(faucet)
    return state, wallet, addresses
