"""The set of unspent outputs (UTXO) and the rules for transactions."""

from .address import address_to_key
from .transaction import create_output, signatures_are_correct, transaction_id

START_STAKE = 50
FAUCET = 100
REWARD = 10
USER_TYPES = ("transfer", "stake", "unstake")
PROGRAM_TYPES = {"genesis": START_STAKE, "faucet": FAUCET, "reward": REWARD}
FIELDS = {"id", "type", "inputs", "outputs", "note", "timestamp"}


class State:
    """What is known after some transactions. It is always calculated and never saved in the file."""

    def __init__(self):
        self.unspent = {}  # (transaction id, output number) -> output
        self.spent = set()  # (transaction id, output number)
        self.names = {}  # address -> account name
        self.transaction_ids = set()

    def copy(self):
        other = State()
        other.unspent = dict(self.unspent)
        other.spent = set(self.spent)
        other.names = dict(self.names)
        other.transaction_ids = set(self.transaction_ids)
        return other

    def outputs_of(self, address, locked):
        """The unspent outputs of one account as (reference, amount) pairs."""
        return [
            (reference, output["amount"]) for reference, output in self.unspent.items()
            if output["address"] == address and output.get("locked", False) == locked
        ]

    def balance(self, address):
        """Return (available, locked): two sums of unspent outputs."""
        available = sum(amount for _, amount in self.outputs_of(address, locked=False))
        locked = sum(amount for _, amount in self.outputs_of(address, locked=True))
        return available, locked

    def stakes(self):
        """The locked coins of every validator."""
        result = {}
        for output in self.unspent.values():
            if output.get("locked"):
                result[output["address"]] = result.get(output["address"], 0) + output["amount"]
        return result

    def total_coins(self):
        return sum(output["amount"] for output in self.unspent.values())

    def apply(self, transaction):
        """Spend the inputs and add the outputs. The transaction must be checked before."""
        for item in transaction["inputs"]:
            reference = (item["id"], item["output"])
            del self.unspent[reference]
            self.spent.add(reference)
        for number, output in enumerate(transaction["outputs"]):
            self.unspent[(transaction["id"], number)] = output
        if transaction["type"] in ("genesis", "faucet"):
            self.names[transaction["outputs"][0]["address"]] = transaction["note"]
        self.transaction_ids.add(transaction["id"])


def check_transaction(transaction, state):
    """Return the reason why the transaction must be rejected, or None."""
    try:
        if set(transaction) != FIELDS or not isinstance(transaction["note"], str):
            return "damaged transaction data"
        if transaction_id(transaction) != transaction["id"]:
            return "wrong transaction id"
        error = check_outputs(transaction["outputs"])
        if error:
            return error
        if transaction["type"] in PROGRAM_TYPES:
            error = check_program_transaction(transaction, state)
        elif transaction["type"] in USER_TYPES:
            error = check_user_transaction(transaction, state)
        else:
            error = "unknown transaction type"
        if error is None and transaction["id"] in state.transaction_ids:
            error = "this transaction id is already used"
        return error
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return "damaged transaction data"


def check_outputs(outputs):
    if not outputs:
        return "there are no outputs"
    for output in outputs:
        if type(output["amount"]) is not int or output["amount"] <= 0:
            return "an amount is not a positive whole number"
        if output != create_output(output["address"], output["amount"], output.get("locked") is True):
            return "damaged transaction data"
    return None


def check_program_transaction(transaction, state):
    """genesis, faucet and reward: no inputs and one output with a fixed amount."""
    kind = transaction["type"]
    outputs = transaction["outputs"]
    if transaction["inputs"] or len(outputs) != 1 or outputs[0]["amount"] != PROGRAM_TYPES[kind]:
        return f"a {kind} must have no inputs and one output of {PROGRAM_TYPES[kind]} coins"
    if outputs[0].get("locked", False) != (kind == "genesis"):
        return "only the genesis output must be locked"
    address = outputs[0]["address"]
    if kind == "reward":
        return None if address in state.names else "the receiver has no account"
    address_to_key(address)  # a ValueError if it is not a public key
    if address in state.names:
        return "this account already received its starting coins"
    if not transaction["note"].strip() or transaction["note"] in state.names.values():
        return "the account name is empty or already used"
    return None


def check_user_transaction(transaction, state):
    """transfer, stake and unstake: the eight rules of Task 4 (the amounts are already checked)."""
    kind, inputs, outputs = transaction["type"], transaction["inputs"], transaction["outputs"]
    if not inputs:
        return "there are no inputs"
    references = [(item["id"], item["output"]) for item in inputs]
    if len(set(references)) != len(references):
        return "the same output is used twice"
    for reference in references:
        if reference in state.spent:
            return "an input is already spent"
        if reference not in state.unspent:
            return "an input does not exist"
    sender = inputs[0]["sender"]
    used = [state.unspent[reference] for reference in references]
    if any(output["address"] != sender for output in used) or any(i["sender"] != sender for i in inputs):
        return "an input does not belong to the sender"
    if not signatures_are_correct(transaction):
        return "wrong signature"
    if sum(output["amount"] for output in used) != sum(output["amount"] for output in outputs):
        return "the sum of inputs is not equal to the sum of outputs"
    if any(output["address"] not in state.names for output in outputs):
        return "the receiver has no account"

    locked_inputs = [output for output in used if output.get("locked")]
    locked_outputs = [output for output in outputs if output.get("locked")]
    if kind == "unstake":
        if len(locked_inputs) != len(used) or locked_outputs:
            return "an unstake must turn locked coins into ordinary coins"
        if sum(state.stakes().values()) == sum(output["amount"] for output in used):
            return "nobody would have locked coins, so nobody could create the next block"
    elif locked_inputs:
        return f"a {kind} cannot spend locked coins"
    elif len(locked_outputs) != (1 if kind == "stake" else 0):
        return f"wrong number of locked outputs in a {kind}"
    if kind != "transfer" and any(output["address"] != sender for output in outputs):
        return f"a {kind} must return all coins to the sender"
    return None
