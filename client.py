"""Console client. Start it in several windows with different names:

    python3 client.py Client1
    python3 client.py Client2
"""

import argparse

from blockchain import ledger
from blockchain.address import short_address
from blockchain.block import block_records
from blockchain.merkle import apply_proof, build_proof
from blockchain.storage import StorageError, load_chain
from blockchain.verification import verify_chain
from blockchain.wallet import Wallet, create_stake, create_transfer, create_unstake

STUDENT = "Darkhan Tynyshtyk, SE-2523"
START_VALIDATOR = "Victor"

MENU = """ 1. Create an account              7. Create block
 2. Show accounts and balances     8. Verify
 3. Send coins                     9. Show blocks and block details
 4. Stake (lock) coins            10. Find a transaction by ID
 5. Unstake (unlock) coins        11. Show the transactions of one account
 6. Show waiting transactions     12. Check a transaction with a Merkle proof
 0. Exit"""


def show_menu(path, wallet, client):
    chain = load_chain(path)
    print(f"\n=== My Blockchain: Proof of Stake ===   student: {STUDENT}")
    print(f"Client: {client}   file: {path}   wallet: {wallet.path}   "
          f"blocks: {len(chain['blocks'])}   waiting: {len(chain['waiting'])}")
    print(MENU)


# ---------- questions ----------

def ask_number(question, count):
    """Ask for a number from 0 to count - 1."""
    answer = input(question).strip()
    if answer.isdecimal() and int(answer) < count:
        return int(answer)
    raise ValueError(f"please enter a number from 0 to {count - 1}")


def ask_account(question, state):
    """Ask for an account name and return its address."""
    name = input(question).strip()
    for address, account_name in state.names.items():
        if account_name == name:
            return address
    raise ValueError(f"there is no account with the name '{name}'")


def ask_amount():
    answer = input("Amount: ").strip()
    try:
        return int(answer)
    except ValueError:
        raise ValueError("the amount must be a positive whole number") from None


# ---------- text for the console ----------

def full_name(address, state):
    return f"{state.names.get(address, '?')} ({short_address(address)})"


def describe(transaction, state):
    """One line about a transaction."""
    receiver = transaction["outputs"][0]
    sender = f"{state.names.get(transaction['inputs'][0]['sender'], '?')} -> " if transaction["inputs"] else "-> "
    return (f"{transaction['id'][:12]}  {transaction['type']:<8}  "
            f"{sender}{state.names.get(receiver['address'], '?')}: {receiver['amount']}   {transaction['note']}")


def show_transaction(transaction, block_number, state, outputs):
    print(f"Transaction {transaction['id']}")
    print(f"  status : {'waiting' if block_number is None else f'confirmed in block {block_number}'}")
    print(f"  type   : {transaction['type']}")
    print(f"  time   : {transaction['timestamp']}")
    print(f"  note   : {transaction['note']}")
    print("  inputs :" + ("" if transaction["inputs"] else " none"))
    for item in transaction["inputs"]:
        amount = outputs[(item["id"], item["output"])]["amount"]
        print(f"    {amount} from {full_name(item['sender'], state)}, output {item['output']} of {item['id'][:12]}…")
        print(f"    signature {item['signature'][:32]}…")
    print("  outputs:")
    for number, output in enumerate(transaction["outputs"]):
        locked = "  (locked)" if output.get("locked") else ""
        print(f"    {number}. {output['amount']} -> {full_name(output['address'], state)}{locked}")


def show_block(block, state):
    header = block["header"]
    print(f"Block {header['number']}")
    print(f"  time          : {header['time']}")
    print(f"  block hash    : {block['hash']}")
    print(f"  previous hash : {header['previous_hash']}")
    print(f"  Merkle root   : {header['merkle_root']}")
    if "signature" in header:
        print(f"  validator     : {full_name(header['validator'], state)}")
        print(f"  signature     : {header['signature'][:64]}…")
    else:
        print("  validator     : nobody (genesis block, no signature)")
    show_block_transactions(block, state)


def show_block_transactions(block, state):
    print("  transactions:")
    for number, transaction in enumerate(block["transactions"]):
        print(f"    {number}. {describe(transaction, state)}")


def all_transactions(chain):
    """Return (block number, transaction) pairs. The number is None for waiting transactions."""
    result = [(number, transaction) for number, block in enumerate(chain["blocks"])
              for transaction in block["transactions"]]
    return result + [(None, transaction) for transaction in chain["waiting"]]


# ---------- commands ----------

def command_create_account(path, wallet):
    name = input("Name of the new account: ").strip()
    address = ledger.create_account(path, wallet, name)
    print(f"Account {name} ({short_address(address)}) is created. Its 100 coins wait for the next block.")
    print(f"Address: {address}")


def command_accounts(path, wallet):
    _, confirmed, waiting_state = ledger.load_states(path)
    print(f"{'Account':<24}{'Available':>10}{'Locked':>8}   Key in this wallet")
    for address in waiting_state.names:
        available, locked = confirmed.balance(address)
        note = "" if address in confirmed.names else "   (waiting for its first block)"
        key = "yes" if wallet.keys(address) else "no"
        print(f"{full_name(address, waiting_state):<24}{available:>10}{locked:>8}   {key}{note}")


def accept(path, transaction):
    ledger.submit(path, transaction)
    print(f"Accepted. The transaction is waiting for the next block.\nID: {transaction['id']}")


def command_send(path, wallet):
    state = ledger.load_states(path)[2]
    sender = ask_account("From (name): ", state)
    receiver = ask_account("To (name): ", state)
    amount = ask_amount()
    note = input("Note: ").strip()
    accept(path, create_transfer(state, wallet, sender, receiver, amount, note))


def command_stake(path, wallet):
    state = ledger.load_states(path)[2]
    account = ask_account("Account (name): ", state)
    accept(path, create_stake(state, wallet, account, ask_amount()))


def command_unstake(path, wallet):
    state = ledger.load_states(path)[2]
    account = ask_account("Account (name): ", state)
    locked = state.outputs_of(account, locked=True)
    if not locked:
        raise ValueError("this account has no locked coins")
    for number, (reference, amount) in enumerate(locked):
        print(f"  {number}. {amount} locked in {reference[0][:12]}…")
    number = ask_number("Which locked output: ", len(locked))
    accept(path, create_unstake(state, wallet, account, locked[number][0]))


def command_waiting(path, wallet):
    chain, _, state = ledger.load_states(path)
    print(f"Waiting transactions: {len(chain['waiting'])}")
    for transaction in chain["waiting"]:
        print(f"  {describe(transaction, state)}")


def command_create_block(path, wallet):
    block, wrong = ledger.create_next_block(path, wallet)
    for transaction, reason in wrong:
        print(f"A waiting transaction was removed: {reason}")
    print("New block created")
    show_block(block, ledger.load_states(path)[1])


def command_verify(path, wallet):
    print(verify_chain(load_chain(path)["blocks"]))


def command_blocks(path, wallet):
    chain, state, _ = ledger.load_states(path)
    blocks = chain["blocks"]
    for block in blocks:
        header = block["header"]
        print(f"{header['number']:>3}  {state.names.get(header['validator'], 'genesis'):<10} "
              f"transactions: {len(block['transactions']):<3} hash: {block['hash'][:16]}…")
    answer = input("Block number for details, 'all', or Enter to go back: ").strip()
    if answer == "all":
        for block in blocks:
            show_block(block, state)
    elif answer.isdecimal() and int(answer) < len(blocks):
        show_block(blocks[int(answer)], state)
    elif answer:
        print("There is no such block.")


def command_find(path, wallet):
    chain, _, state = ledger.load_states(path)
    text = input("Transaction ID (or its first digits): ").strip().lower()
    transactions = all_transactions(chain)
    outputs = {(transaction["id"], number): output for _, transaction in transactions
               for number, output in enumerate(transaction["outputs"])}
    found = [pair for pair in transactions if text and pair[1]["id"].startswith(text)]
    if not found:
        print("There is no transaction with this ID.")
    elif len(found) > 1:
        print(f"{len(found)} transactions start with these digits. Please enter more digits.")
    else:
        show_transaction(found[0][1], found[0][0], state, outputs)


def history_line(transaction, address, state):
    """Return (from / to, amount, comment) from the side of one account, or None."""
    outputs = transaction["outputs"]
    kind = transaction["type"]
    first = outputs[0]
    if kind in ("stake", "unstake"):
        if first["address"] != address:
            return None
        return ("-", -first["amount"], "locked") if kind == "stake" else ("-", first["amount"], "unlocked")
    if transaction["inputs"] and transaction["inputs"][0]["sender"] == address:
        return f"to {state.names[first['address']]}", -first["amount"], transaction["note"]
    if first["address"] != address:
        return None
    if kind == "genesis":
        return "-", first["amount"], "locked from the start"
    source = f"from {state.names[transaction['inputs'][0]['sender']]}" if transaction["inputs"] else "-"
    return source, first["amount"], transaction["note"] if kind == "transfer" else ""


def command_history(path, wallet):
    chain, confirmed, state = ledger.load_states(path)
    address = ask_account("Account (name): ", state)
    available, locked = confirmed.balance(address)
    print(f"Account: {full_name(address, state)}     Available: {available}     Locked: {locked}\n")
    print(f"{'Block':<9}{'Type':<10}{'From / To':<16}{'Amount':>6}")
    for number, transaction in all_transactions(chain):
        line = history_line(transaction, address, state)
        if line:
            block = "waiting" if number is None else number
            print(f"{block:<9}{transaction['type']:<10}{line[0]:<16}{line[1]:>+6}   {line[2]}")


def command_proof(path, wallet):
    chain, state, _ = ledger.load_states(path)
    blocks = chain["blocks"]
    number = ask_number(f"Block number (0-{len(blocks) - 1}): ", len(blocks))
    block = blocks[number]
    show_block_transactions(block, state)
    index = ask_number("Transaction number: ", len(block["transactions"]))
    records = block_records(block["transactions"])
    proof = build_proof(records, index)
    calculated = apply_proof(records[index], proof)
    root = block["header"]["merkle_root"]
    print(f"Merkle proof, {len(proof)} neighbouring hashes:")
    for side, neighbour in proof:
        print(f"  {side:<5} {neighbour}")
    print(f"Calculated root : {calculated}")
    print(f"Root in header  : {root}")
    print(f"{'OK: the transaction belongs' if calculated == root else 'FAILED: it does not belong'} to block {number}")


COMMANDS = {
    "1": command_create_account,
    "2": command_accounts,
    "3": command_send,
    "4": command_stake,
    "5": command_unstake,
    "6": command_waiting,
    "7": command_create_block,
    "8": command_verify,
    "9": command_blocks,
    "10": command_find,
    "11": command_history,
    "12": command_proof,
}


def run_command(choice, path, wallet):
    """Run one command. Every command reads the shared file again."""
    if choice not in COMMANDS:
        print("Please choose a number from the menu.")
        return
    try:
        COMMANDS[choice](path, wallet)
    except (StorageError, ValueError) as error:
        print(f"Rejected: {error}")
    except (KeyError, TypeError, AttributeError, IndexError):
        print("Error: the file has damaged data. Choose Verify to find the first error.")


def main():
    parser = argparse.ArgumentParser(description="Console client of a small learning blockchain")
    parser.add_argument("client", help="name of this window, for example Client1")
    parser.add_argument("--file", default="pos_chain.json", help="shared blockchain file")
    parser.add_argument("--wallet", default="wallet.json", help="file with the private keys")
    arguments = parser.parse_args()
    wallet = Wallet(arguments.wallet)

    try:
        ledger.start_chain(arguments.file, wallet, START_VALIDATOR)
        while True:
            show_menu(arguments.file, wallet, arguments.client)
            choice = input("Choose: ").strip()
            if choice == "0":
                return
            run_command(choice, arguments.file, wallet)
    except (StorageError, OSError) as error:
        print(f"Error: {error}")
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
