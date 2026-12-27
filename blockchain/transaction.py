"""Transactions: their fields, their id and their signatures."""

import json
from datetime import datetime, timezone

from sha256_scratch import sha256_hex
from signature_scratch import sign, verify

from .address import address_to_key, key_to_address


def current_time():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def to_text(data):
    """Sorted JSON gives the same text for the same values."""
    return json.dumps(data, sort_keys=True)


def text_to_sign(transaction):
    """All fields without the id and the signatures. The id and the signatures are made from this text."""
    fields = {name: value for name, value in transaction.items() if name != "id"}
    fields["inputs"] = [
        {name: value for name, value in item.items() if name != "signature"}
        for item in transaction["inputs"]
    ]
    return to_text(fields)


def transaction_id(transaction):
    return sha256_hex(text_to_sign(transaction))


def create_output(address, amount, locked=False):
    output = {"address": address, "amount": amount}
    if locked:
        output["locked"] = True
    return output


def create_transaction(kind, outputs, note="", references=(), keys=None):
    """Create a transaction. References are (transaction id, output number) pairs.

    keys is the (public_key, private_key) pair of the sender. It is not needed without inputs.
    """
    sender = key_to_address(keys[0]) if keys else None
    transaction = {
        "type": kind,
        "inputs": [{"id": id_, "output": number, "sender": sender} for id_, number in references],
        "outputs": outputs,
        "note": note,
        "timestamp": current_time(),
    }
    text = text_to_sign(transaction)
    transaction["id"] = sha256_hex(text)
    if transaction["inputs"]:
        signature = f"{sign(text, keys[1]):x}"  # every input has the same sender and the same text
        for item in transaction["inputs"]:
            item["signature"] = signature
    return transaction


def signatures_are_correct(transaction):
    """Check the signature of every input with the public key of its sender."""
    text = text_to_sign(transaction)
    return all(
        verify(text, int(item["signature"], 16), address_to_key(item["sender"]))
        for item in transaction["inputs"]
    )
