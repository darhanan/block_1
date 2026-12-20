"""Console client. Start it in several windows with different miner names:

    python3 client.py Miner1
    python3 client.py Miner2
"""

import argparse

from blockchain.merkle import apply_proof, build_proof
from blockchain.mining import mine_block
from blockchain.storage import StorageError, add_record, load_chain
from blockchain.verification import verify_chain

AUTHOR = "Darkhan Tynyshtyk"
INTERFACE = "Darkhan Tynyshtyk"

MENU = """1. Add a record
2. Show waiting records
3. Mine
4. Verify
5. Show blocks and block details
6. Check a record with a Merkle proof
0. Exit"""


def show_menu(path, miner):
    blocks = len(load_chain(path)["blocks"])
    print(f"\n=== My Blockchain ===   author: {AUTHOR}   interface: {INTERFACE}")
    print(f"Miner: {miner:<14} file: {path:<14} blocks: {blocks}")
    print(MENU)


def ask_number(question, count):
    """Ask for a number from 0 to count - 1. Return None if the answer is wrong."""
    answer = input(question).strip()
    if answer.isdecimal() and int(answer) < count:
        return int(answer)
    print(f"Please enter a number from 0 to {count - 1}.")
    return None


def command_add(path, miner):
    add_record(path, input("Record (for example Alice -> Bob: 30): "))
    print("The record is waiting for the next block.")


def command_waiting(path, miner):
    waiting = load_chain(path)["waiting"]
    print(f"Waiting records: {len(waiting)}")
    for record in waiting:
        print(f"  {record}")


def command_mine(path, miner):
    block = mine_block(path, miner)
    print("New block mined")
    print(f"  block number : {block['header']['number']}")
    print(f"  records      : {len(block['records'])}")
    print(f"  Merkle root  : {block['header']['merkle_root']}")
    print(f"  found number : {block['header']['nonce']}")
    print(f"  block hash   : {block['hash']}")


def command_verify(path, miner):
    print(verify_chain(load_chain(path)["blocks"]))


def show_block(block):
    header = block["header"]
    print(f"Block {header['number']}")
    print(f"  time          : {header['time']}")
    print(f"  miner         : {header['miner']}")
    print(f"  previous hash : {header['previous_hash']}")
    print(f"  Merkle root   : {header['merkle_root']}")
    print(f"  found number  : {header['nonce']}")
    print(f"  block hash    : {block['hash']}")
    show_records(block)


def show_records(block):
    print("  records:")
    for number, record in enumerate(block["records"]):
        print(f"    {number}. {record}")


def command_blocks(path, miner):
    blocks = load_chain(path)["blocks"]
    for block in blocks:
        header = block["header"]
        print(f"{header['number']:>3}  {header['miner']:<10} records: {len(block['records']):<3} "
              f"number: {header['nonce']:<5} hash: {block['hash'][:16]}...")
    answer = input("Block number for details, 'all', or Enter to go back: ").strip()
    if answer == "all":
        for block in blocks:
            show_block(block)
    elif answer.isdecimal() and int(answer) < len(blocks):
        show_block(blocks[int(answer)])
    elif answer:
        print("There is no such block.")


def command_proof(path, miner):
    blocks = load_chain(path)["blocks"]
    number = ask_number(f"Block number (0-{len(blocks) - 1}): ", len(blocks))
    if number is None:
        return
    block = blocks[number]
    show_records(block)
    index = ask_number("Record number: ", len(block["records"]))
    if index is None:
        return
    proof = build_proof(block["records"], index)
    text = input("Text to check (Enter = the saved record): ").strip() or block["records"][index]

    root = block["header"]["merkle_root"]
    calculated = apply_proof(text, proof)
    print(f"Record: {text}")
    print(f"Merkle proof, {len(proof)} neighbouring hashes:")
    for side, neighbour in proof:
        print(f"  {side:<5} {neighbour}")
    print(f"Calculated root : {calculated}")
    print(f"Root in header  : {root}")
    if calculated == root:
        print(f"OK: the record belongs to block {number}")
    else:
        print(f"FAILED: the record does not belong to block {number}")


COMMANDS = {
    "1": command_add,
    "2": command_waiting,
    "3": command_mine,
    "4": command_verify,
    "5": command_blocks,
    "6": command_proof,
}


def run_command(choice, path, miner):
    """Run one command. Every command reads the shared file again."""
    if choice not in COMMANDS:
        print("Please choose a number from the menu.")
        return
    try:
        COMMANDS[choice](path, miner)
    except (StorageError, ValueError) as error:
        print(f"Error: {error}")
    except (KeyError, TypeError, AttributeError):
        print("Error: the file has damaged blocks. Choose Verify to find the first one.")


def main():
    parser = argparse.ArgumentParser(description="Console client of a small learning blockchain")
    parser.add_argument("miner", help="name of the miner, for example Miner1")
    parser.add_argument("--file", default="chain.json", help="shared blockchain file")
    arguments = parser.parse_args()
    miner = arguments.miner.strip()
    if not miner:
        parser.error("the miner name is empty")

    while True:
        try:
            show_menu(arguments.file, miner)
            choice = input("Choose: ").strip()
            if choice == "0":
                return
            run_command(choice, arguments.file, miner)
        except (StorageError, OSError) as error:
            print(f"Error: {error}")
            return
        except (EOFError, KeyboardInterrupt):
            print()
            return


if __name__ == "__main__":
    main()
