# Blockchain Technologies 1: Assignment 2

**Accounts, signatures, UTXO and Proof of Stake**

Student: Darkhan Tynyshtyk, group SE-2523

## 1. Statement of contribution

I did not do this assignment myself. It was done by Claude Code (Anthropic, model Claude Opus 5.6).

Claude Code wrote the code, the tests, the README and this report, ran the program and took the screenshots.

## 2. Git repository

- Repository: https://github.com/darhanan/block_1
- Branch: `assignment-2`
- Last commit of Assignment 1: `3cbd936f2666ab98d1c8cf3aaab5de07d44e0c89`
- Last commit of Assignment 2: `{{LAST_COMMIT}}`

Output of `git shortlog -sn`. The Assignment 2 commits were made by Claude Code from the student's Git account and have the line `Co-Authored-By: Claude Opus 5.6`:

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
| 1. Asymmetric encryption | Nothing | Claude Code: `rsa_scratch/` and `tests/test_rsa.py` | 0c55506 |
| 2. Digital signature | Nothing | Claude Code: `signature_scratch/`, `tests/test_signature.py` and `examples/crypto_demo.py` | 777919d |
| 3. Accounts and wallets | Nothing | Claude Code: `blockchain/address.py`, `blockchain/wallet.py` and tests in `tests/test_transactions.py` | a997136 |
| 4. Transactions and UTXO | Nothing | Claude Code: `blockchain/transaction.py`, `blockchain/utxo.py` and `tests/test_transactions.py` | 48430bb |
| 5. Proof of Stake | Nothing | Claude Code: `blockchain/proof_of_stake.py`, `blockchain/block.py`, `examples/stake_experiment.py` and tests | 76da9c9 |
| 6. Full verification | Nothing | Claude Code: `blockchain/verification.py`, `blockchain/ledger.py`, `examples/attacks.py` and `tests/test_verification.py` | bfae1fa |
| 7. Console client and explorer | Nothing | Claude Code: `client.py` and `tests/test_client.py` | 9475360 |

## 4. Screenshots of the running program

**Two clients with the same file.** Client1 creates Alice, Client2 creates Bob. Client1 creates block 1 and sends 30 coins, and Client2 creates block 2 and shows the balances.

![Two clients](screenshots-2/1_two_clients.png)

**Stake and rejection.** Bob locks 50 coins and then cannot send all 130.

![Rejected transaction](screenshots-2/2_rejected.png)

**Accounts with available and locked balances, and the transactions of Alice.** The first table was printed before Client2 created blocks 6-8.

![Accounts](screenshots-2/3_accounts.png)

**Blocks 2 and 5 in the explorer.** They contain three transfers: Alice to Bob, Bob to Carol and Carol to Alice. The list shows that both Victor and Bob were chosen.

![Blocks](screenshots-2/4_blocks.png)

**Transaction search by ID and Merkle proof.**

![Transaction](screenshots-2/5_transaction_and_proof.png)

**Successful verification in the second client.**

![Verification](screenshots-2/6_verify.png)

**Four attacks, each in its own copy of the file.**

![Attacks](screenshots-2/7_attacks.png)

**The copy with the double spend, opened in the client.**

![Attack in the client](screenshots-2/8_attack_in_client.png)

**Experiment with 100 blocks.** The shares are close to the stakes but not equal, because every choice is like a random draw.

![Experiment](screenshots-2/9_experiment.png)

**RSA and the three signature cases.**

![RSA and signature](screenshots-2/0_crypto_demo.png)

## 5. Tasks

### Task 1. Asymmetric encryption

**Code snippet:** `rsa_scratch/numbers.py`, lines 15-24

```python
def power_mod(base, exponent, modulus):
    """base ** exponent % modulus by square and multiply: one step for each bit of the exponent."""
    result = 1 % modulus
    base %= modulus
    while exponent > 0:
        if exponent & 1:
            result = result * base % modulus
        base = base * base % modulus
        exponent >>= 1
    return result
```

**Written by:** Claude Code, all lines.

**Use of tools:** Claude Code. Asked for: RSA from scratch without cryptographic libraries, with keys of 512 bits. Received: the number theory functions, key generation, encryption, decryption and tests.

**Explanation:** The function calculates `base ** exponent % modulus` without the built-in `pow`. It goes through the bits of the exponent: the base is squared for every bit, and the result is multiplied only when the bit is 1. For a 512-bit exponent this takes at most 1024 multiplications, while a simple loop would never finish. The remainder is taken after every step, so the numbers stay small. This is the key part because encryption, decryption, signatures and the Miller-Rabin check all use it. With `p = 61` and `q = 53` the program encrypts 65 to 2790 and decrypts it back.

### Task 2. Digital signature

**Code snippet:** `signature_scratch/signature.py`, lines 12-21

```python
def sign(message, private_key):
    """Return the signature as a number."""
    return apply_key(hash_number(message), private_key)


def verify(message, signature, public_key):
    """Return True if the signature was made for this message by the owner of the public key."""
    if type(signature) is not int or not 0 <= signature < public_key[0]:
        return False
    return apply_key(signature, public_key) == hash_number(message)
```

**Written by:** Claude Code, all lines.

**Use of tools:** Claude Code. Asked for: A signature that imports the hash from Assignment 1 and the RSA from Task 1. Received: `sign`, `verify`, tests and a demo.

**Explanation:** `sign` hashes the message and applies the private key to the hash. `verify` applies the public key to the signature and compares the result with a new hash of the message. The hash has 256 bits and `n` has 512 bits, so the hash is always smaller than `n`. Only the owner of the private key can make a number that passes this check. This is the key part because transactions and blocks are both protected by these two functions. In the demo only the valid signature passes; the changed message and the wrong public key fail.

### Task 3. Accounts and wallets

**Code snippet:** `blockchain/wallet.py`, lines 30-38

```python
    def create_account(self, name):
        """Return the address of a new key pair. An account that is already in the wallet is used again."""
        accounts = self.accounts()
        if name not in accounts:
            public, (_, d) = generate_keys()
            accounts[name] = {"address": key_to_address(public), "private": f"{d:x}"}
            save_json(self.path, {"accounts": accounts})
            os.chmod(self.path, 0o600)  # only the owner of the file can read the private keys
        return accounts[name]["address"]
```

**Written by:** Claude Code, all lines.

**Use of tools:** Claude Code. Asked for: Accounts with a separate wallet file and a faucet of 100 coins. Received: addresses, the wallet class, the faucet transaction and tests.

**Explanation:** The method creates an RSA key pair and uses the public key as the address. The private key is saved only in the wallet file, and the rights of this file are limited to its owner. If the name is already in the wallet, the same key is used again and is not overwritten. After this step the program puts a faucet transaction of 100 coins on the waiting list. This is the key part because the private key exists only here: without it, nobody can spend the coins of the account.

### Task 4. Transactions and UTXO

**Code snippet:** `blockchain/utxo.py`, lines 126-141

```python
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
```

**Written by:** Claude Code, all lines.

**Use of tools:** Claude Code. Asked for: Signed transactions, the UTXO set and the eight rejection rules. Received: the transaction format, the `State` class, the rules and a test for each rule.

**Explanation:** The snippet contains the main rejection rules. It checks that no output is used twice, that every input exists and is unspent, and that it belongs to the sender. Then it checks the signature and compares the sum of inputs with the sum of outputs. The first broken rule is returned as text, and the console prints it. This is the key part because the wallet, the creation of blocks and the verification all use the same function. In the demonstration, Alice's output of 100 was spent and replaced with 30 for Bob and 70 for Alice.

### Task 5. Proof of Stake

**Code snippet:** `blockchain/proof_of_stake.py`, lines 12-20

```python
def choose_validator(previous_hash, number, stakes):
    """Return the address that must create this block. Everyone gets the same answer."""
    seed = int(sha256_hex(previous_hash + str(number)), 16)
    ticket = seed % sum(stakes.values())
    running_total = 0
    for address in sorted(stakes):
        running_total += stakes[address]
        if running_total > ticket:
            return address
```

**Written by:** Claude Code, all lines.

**Use of tools:** Claude Code. Asked for: Proof of Stake in place of mining, and the 100-block experiment. Received: the choice of the validator, signed blocks, rewards, the experiment and tests.

**Explanation:** The function hashes the previous block hash together with the block number and takes the remainder by the total stake. This gives a ticket from 0 to the total stake minus 1. The validators are sorted by address, and their stakes are added until the running total is greater than the ticket. A larger stake covers more tickets, so its chance is proportionally larger. This is the key part because every client can repeat the calculation and get the same validator. In the experiment the stakes 50, 30 and 20 created 48, 28 and 24 blocks.

### Task 6. Full verification

**Code snippet:** `blockchain/verification.py`, lines 77-88

```python
def replay_chain(blocks):
    """Start with an empty state, check every block and return the final state."""
    if not blocks:
        raise ChainError("Block 0: missing genesis block")
    state = State()
    previous_hash = NO_PREVIOUS_HASH
    for number, block in enumerate(blocks):
        error = add_block(block, number, previous_hash, state)
        if error:
            raise ChainError(f"Block {number}: {error}")
        previous_hash = block["hash"]
    return state
```

**Written by:** Claude Code, all lines.

**Use of tools:** Claude Code. Asked for: Verification that repeats the whole chain, and four attacks. Received: the checks, the attack script and tests.

**Explanation:** The function starts with an empty state and goes through the blocks from the genesis block. `add_block` checks one block with the stakes from before it, applies its transactions and compares the total number of coins with the formula. The first error stops the check and is reported with the block number. Nothing in the file is trusted, because every balance is calculated again. This is the key part because all other operations use the same replay, so a client refuses to work with a damaged chain. All four attacks were found, for example `Block 9: wrong validator, it was the turn of Victor`.

### Task 7. Console client and explorer

**Code snippet:** `client.py`, lines 147-153

```python
def command_send(path, wallet):
    state = ledger.load_states(path)[2]
    sender = ask_account("From (name): ", state)
    receiver = ask_account("To (name): ", state)
    amount = ask_amount()
    note = input("Note: ").strip()
    accept(path, create_transfer(state, wallet, sender, receiver, amount, note))
```

**Written by:** Claude Code, all lines.

**Use of tools:** Claude Code. Asked for: A console client with accounts, stakes, blocks and an explorer. Received: the menu with 12 commands and a test that runs the demonstration scenario in two clients.

**Explanation:** The command reads the shared file and calculates the state with the waiting transactions. It asks for the names, the amount and the note. `create_transfer` chooses the outputs, adds the change and signs the transaction with the key from the wallet. `accept` checks it once more and only then puts it on the waiting list. An error in any step is printed as `Rejected:` with the reason, and the client continues. This is the key part because it connects the wallet, the signature, the UTXO rules and the shared file in one user action.

## 6. Statement of contribution

I did not do this assignment myself. It was done by Claude Code (Anthropic, model Claude Opus 5.6).

Claude Code wrote the code, the tests, the README and this report, ran the program and took the screenshots.
