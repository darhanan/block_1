# Blockchain Technologies 1: Assignment 1

**Bitcoin-style mining: hash, Merkle tree and simple Proof of Work**

Author: Darkhan Tynyshtyk

## 1. Statement of contribution

I wrote and implemented all final code and tests in this project. I used Claude Code as a learning assistant for explanations, planning, reference examples, code review and help with drafting the report. I reviewed and adapted all suggested material before including it in the final project.

I also ran the program and all tests, made the screenshots, checked the results against the assignment and prepared the final report.

## 2. Git repository

- Repository: https://github.com/darhanan/block_1
- Branch: `assignment-1`
- Last commit: `{{LAST_COMMIT}}`

Output of `git shortlog -sn`:

```
{{SHORTLOG}}
```

Output of `git log --oneline`:

```
{{LOG}}
```

## 3. Contribution by task

| Task | Done by me | Done by others or by tools | Commits |
| --- | --- | --- | --- |
| 1. Hash function | I implemented SHA-256 from scratch in `sha256_scratch/sha256.py`, wrote `tests/test_sha256.py`, ran the tests and compared the hashes with the published values. | Claude Code: explanations, reference examples and review suggestions. | e9d0aab |
| 2. Merkle tree | I implemented the Merkle tree and proofs in `blockchain/merkle.py`, wrote `tests/test_merkle.py`, ran the tests and compared the roots with the assignment. | Claude Code: explanations, reference examples and review suggestions. | e9d0aab |
| 3. Blocks and shared file | I implemented the block model and shared JSON storage in `blockchain/block.py` and `blockchain/storage.py`, wrote `tests/test_storage.py` and tested one file with two clients. | Claude Code: explanations, test ideas and review suggestions. | e9d0aab |
| 4. Mining | I implemented Proof of Work in `blockchain/mining.py`, wrote `tests/test_mining.py`, ran the tests and mined three blocks. | Claude Code: explanations, test ideas and review suggestions. | e9d0aab |
| 5. Verification | I implemented chain verification in `blockchain/verification.py`, wrote `tests/test_verification.py` and tested valid and damaged chains. | Claude Code: explanations, test ideas and review suggestions. | e9d0aab |
| 6. Console client | I implemented the console program in `client.py`, wrote `tests/test_client.py` and ran the complete two-client demonstration scenario. | Claude Code: explanations, interface review and report suggestions. | e9d0aab |

## 4. Screenshots of the running program

**Two clients with the same file.** Miner1 adds three records between Alice, Bob and Carol and mines block 1. The menu of Miner2 then shows two blocks.

![Two clients](screenshots/1_two_clients.png)

**Three mined blocks** with their records, Merkle roots, found numbers and hashes.

![Three mined blocks](screenshots/2_three_mined_blocks.png)

**Merkle proof** for the record `Alice -> Bob: 30` in block 1. Two neighbouring hashes are enough to calculate the root.

![Merkle proof](screenshots/3_merkle_proof.png)

**Successful verification and a changed block.** Miner1 first gets `Blockchain is valid`. After a record in the file was changed by hand, both clients report block 1.

![Changed block found](screenshots/4_changed_block_found.png)

**Hash and Merkle tree demos:** the published test values, one traced round, the avalanche effect and a tree with an odd number of leaves.

![Demos](screenshots/5_hash_and_merkle_demos.png)

## 5. Tasks

### Task 1. Hash function from scratch

**Code snippet:** `sha256_scratch/sha256.py`, lines 59-68

```python
def compression_round(state, word, constant):
    """One of the 64 rounds: mix one word and one constant into the 8 registers."""
    a, b, c, d, e, f, g, h = state
    sum1 = rotate_right(e, 6) ^ rotate_right(e, 11) ^ rotate_right(e, 25)
    choice = (e & f) ^ (~e & g)  # e selects bits from f or from g
    temp1 = (h + sum1 + choice + constant + word) & MASK_32
    sum0 = rotate_right(a, 2) ^ rotate_right(a, 13) ^ rotate_right(a, 22)
    majority = (a & b) ^ (a & c) ^ (b & c)  # the bit that most of a, b, c have
    temp2 = (sum0 + majority) & MASK_32
    return [(temp1 + temp2) & MASK_32, a, b, c, (d + temp1) & MASK_32, e, f, g]
```

**Written by:** me. I wrote `sha256_scratch/sha256.py` and `tests/test_sha256.py`.

**Use of tools:** Claude Code. `PROMPTS.md`, sections 3-6: message padding, bit rotation, the order of the register updates and the reference tests. I used explanations and reference examples, then wrote and tested the final implementation myself.

**Explanation:** This function is one of the 64 rounds of SHA-256. It mixes one message word and one round constant into the eight registers `a`-`h`. Only `a` and `e` get new values, and the other registers move one place. `MASK_32` keeps every sum inside 32 bits, because Python integers have no size limit. In my run for `abc`, the first round changed `a` from `6a09e667` to `5d6aebcd`, and `b` received the old `a`. This is the key part because repeating this mixing spreads a small change over the whole hash: `Alice -> Bob: 30` and `Alice -> Bob: 31` differ in 140 of 256 bits.

### Task 2. Merkle tree

**Code snippet:** `blockchain/merkle.py`, lines 10-21

```python
    level = [sha256_hex(record) for record in records]
    levels = [level]
    while len(level) > 1:
        next_level = []
        for i in range(0, len(level), 2):
            left = level[i]
            # An odd level has no right neighbour at the end: repeat the last hash.
            right = level[i + 1] if i + 1 < len(level) else left
            next_level.append(sha256_hex(left + right))
        level = next_level
        levels.append(level)
    return levels
```

**Written by:** me. I wrote `blockchain/merkle.py` and `tests/test_merkle.py`.

**Use of tools:** Claude Code. `PROMPTS.md`, sections 7-9: the tree for three records, the levels and the inclusion proof. I used explanations and test ideas, then wrote and tested the final implementation myself.

**Explanation:** The snippet first hashes every record, and these hashes are the leaves. Then it joins the hashes in pairs as hexadecimal text and hashes each pair until one hash is left. If the last hash has no neighbour, it is joined with itself. In my run with `a, b, c`, the hash `2e7d2c03...` was repeated, and the root was `0bdf27bf...`, as in the assignment. This is the key part because the root depends on every record, and the saved levels also give the neighbours for a Merkle proof.

### Task 3. Blocks and the shared file

**Code snippet:** `blockchain/block.py`, lines 23-33

```python
def create_block(number, previous_hash, miner, records):
    """Create a block whose mining number is still 0."""
    header = {
        "number": number,
        "time": current_time(),
        "previous_hash": previous_hash,
        "merkle_root": merkle_root(records),
        "miner": miner,
        "nonce": 0,
    }
    return {"header": header, "records": list(records), "hash": block_hash(header)}
```

**Written by:** me. I wrote `blockchain/block.py`, `blockchain/storage.py` and `tests/test_storage.py`.

**Use of tools:** Claude Code. `PROMPTS.md`, sections 10-11: the fields of the block and the work of two clients with one file. I used explanations, a reference data model and test ideas, then wrote and tested the final implementation myself.

**Explanation:** The function builds the header with the six required fields and puts the records into the body. The block hash is calculated only from the header, but the header contains the Merkle root, so it also protects the records. `previous_hash` links the block to the one before it. In my run, block 2 contains `00d30750...`, which is the hash of block 1. This is the key part because all later checks use these fields. `blockchain/storage.py` saves the blocks and the waiting records in one JSON file, and both clients read it again for every command.

### Task 4. Mining with simple Proof of Work

**Code snippet:** `blockchain/mining.py`, lines 10-17

```python
def proof_of_work(block):
    """Increase the nonce from 0 until the hash of the header starts with 00."""
    header = block["header"]
    header["nonce"] = 0
    block["hash"] = block_hash(header)
    while not block["hash"].startswith(REQUIRED_PREFIX):
        header["nonce"] += 1
        block["hash"] = block_hash(header)
```

**Written by:** me. I wrote `blockchain/mining.py` and `tests/test_mining.py`.

**Use of tools:** Claude Code. `PROMPTS.md`, sections 12-13: the plan of the search loop and how to debug it. I used explanations and debugging suggestions, then wrote and tested the final implementation myself.

**Explanation:** The loop starts with the number 0 and increases it by 1 until the block hash starts with `00`. Each new number changes the header, so the hash is completely different every time. There is no way to predict a good number, so the program has to try them in order. The average is about 256 attempts. In my run, block 1 needed the number 1322, block 2 needed 56 and block 3 needed only 12. This is the key part because finding the number takes many hashes, but checking it takes one.

### Task 5. Verification with hashes

**Code snippet:** `blockchain/verification.py`, lines 10-26

```python
def find_block_error(block, number, previous_hash):
    """Return the reason why one block is wrong, or None."""
    try:
        header = block["header"]
        if header["number"] != number:
            return "wrong block number"
        if header["previous_hash"] != previous_hash:
            return "wrong previous block hash"
        if merkle_root(block["records"]) != header["merkle_root"]:
            return "wrong Merkle root"
        if block_hash(header) != block["hash"]:
            return "wrong block hash"
        if number > 0 and not block["hash"].startswith(REQUIRED_PREFIX):
            return f"block hash does not start with {REQUIRED_PREFIX}"
    except (KeyError, TypeError, ValueError, AttributeError):
        return "damaged block data"
    return None
```

**Written by:** me. I wrote `blockchain/verification.py` and `tests/test_verification.py`.

**Use of tools:** Claude Code. `PROMPTS.md`, sections 14-15: the list of checks and tests for damaged chains. I used explanations, a checklist and test ideas, then wrote and tested the final implementation myself.

**Explanation:** The function checks one block: its number, the link to the previous block, the Merkle root, the block hash and the `00` rule (not for the genesis block). It returns the first reason it finds, or `None` if the block is correct. `verify_chain` calls it for every block from the genesis block and adds the block number. In my run, the program first printed `Blockchain is valid`. After I changed a record in the file, both clients printed `Block 1: wrong Merkle root`. This is the key part because it calculates the hashes again and does not trust the saved ones.

### Task 6. Console client

**Code snippet:** `client.py`, lines 139-149

```python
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
```

**Written by:** me. I wrote `client.py` and `tests/test_client.py`.

**Use of tools:** Claude Code. `PROMPTS.md`, sections 16-17: the menu structure and checks for wrong input. I used explanations, reference examples and review suggestions, then wrote and tested the final implementation myself.

**Explanation:** The function finds the chosen command in the dictionary `COMMANDS` and runs it. Every command reads the shared file again, so a client sees the blocks mined in the other window. In my run, the menu of Miner2 changed from `blocks: 1` to `blocks: 2` after Miner1 mined a block. An unknown choice or an empty record prints a message and does not stop the program. This is the key part because it connects the menu with the modules from Tasks 1-5.

## 6. Statement of contribution

I wrote and implemented all final code and tests in this project. I used Claude Code as a learning assistant for explanations, planning, reference examples, code review and help with drafting the report. I reviewed and adapted all suggested material before including it in the final project.

I also ran the program and all tests, made the screenshots, checked the results against the assignment and prepared the final report.
