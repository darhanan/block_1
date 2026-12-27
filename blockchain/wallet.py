"""The wallet: private keys in a separate file, balances and new transactions."""

import json
import os

from rsa_scratch import generate_keys

from .address import address_to_key, key_to_address
from .storage import StorageError, save_json
from .transaction import create_output, create_transaction
from .utxo import FAUCET


class Wallet:
    """One wallet file can hold several accounts. The file is read again for every operation."""

    def __init__(self, path):
        self.path = path

    def accounts(self):
        """Return {name: {"address": ..., "private": ...}}."""
        if not os.path.exists(self.path):
            return {}
        try:
            with open(self.path, encoding="utf-8") as file:
                return json.load(file)["accounts"]
        except (ValueError, KeyError, TypeError) as error:
            raise StorageError(f"{self.path} is not a wallet file") from error

    def create_account(self, name):
        """Return the address of a new key pair. An account that is already in the wallet is used again."""
        accounts = self.accounts()
        if name not in accounts:
            public, (_, d) = generate_keys()
            accounts[name] = {"address": key_to_address(public), "private": f"{d:x}"}
            save_json(self.path, {"accounts": accounts})
            os.chmod(self.path, 0o600)  # only the owner of the file can read the private keys
        return accounts[name]["address"]

    def keys(self, address):
        """Return (public_key, private_key), or None if the key is not in this wallet."""
        for account in self.accounts().values():
            if account["address"] == address:
                public = address_to_key(address)
                return public, (public[0], int(account["private"], 16))
        return None

    def sender_keys(self, address):
        keys = self.keys(address)
        if keys is None:
            raise ValueError("this wallet does not have the private key of the account")
        return keys


def create_faucet(address, name):
    """The special transaction that gives a new account its first coins and its name."""
    return create_transaction("faucet", [create_output(address, FAUCET)], note=name)


def choose_outputs(state, address, amount):
    """Take available outputs until their sum is enough. Return (references, sum)."""
    if amount <= 0:
        raise ValueError("the amount must be a positive whole number")
    available, locked = state.balance(address)
    if amount > available:
        raise ValueError(f"not enough coins: {amount} needed, {available} available, {locked} locked")
    references, total = [], 0
    for reference, value in state.outputs_of(address, locked=False):
        if total >= amount:
            break
        references.append(reference)
        total += value
    return references, total


def pay(kind, state, wallet, sender, receiver, amount, note):
    """Spend whole outputs and return the change to the sender."""
    keys = wallet.sender_keys(sender)
    references, total = choose_outputs(state, sender, amount)
    outputs = [create_output(receiver, amount, locked=kind == "stake")]
    if total > amount:
        outputs.append(create_output(sender, total - amount))
    return create_transaction(kind, outputs, note, references, keys)


def create_transfer(state, wallet, sender, receiver, amount, note=""):
    return pay("transfer", state, wallet, sender, receiver, amount, note)


def create_stake(state, wallet, sender, amount, note=""):
    return pay("stake", state, wallet, sender, sender, amount, note)


def create_unstake(state, wallet, sender, reference, note=""):
    """Unlock one whole locked output."""
    keys = wallet.sender_keys(sender)
    amount = state.unspent[reference]["amount"]
    return create_transaction("unstake", [create_output(sender, amount)], note, [reference], keys)
