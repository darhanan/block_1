# My Blockchain: accounts, signatures, UTXO and Proof of Stake

Blockchain Technologies 1, Assignment 2. Student: Darkhan Tynyshtyk, SE-2523.

A small blockchain that runs as a console program on one computer. It continues Assignment 1: the SHA-256
library and the Merkle tree are imported without changes. The mining version stays in the branch
`assignment-1`. It is written in Python and uses only the standard library.

> **Warning: learning project only.** The keys are small, the code is simplified and has not been audited.
> Never use it for real data or real money.

## How to run

You need Python 3.9 or newer. There is nothing to install. Open two terminal windows in the project folder:

```
python3 client.py Client1
python3 client.py Client2
```

Both clients use `pos_chain.json` (the blockchain) and `wallet.json` (the private keys) in the current folder.
The first start creates the starting validator Victor with 50 locked coins. Other files can be chosen with
`--file` and `--wallet`. To start again, delete both files. Git ignores them, so private keys are not committed.

Tests and demos:

```
python3 -m unittest                        # all tests
python3 -m examples.crypto_demo            # RSA example, encryption, three signature cases
python3 -m examples.stake_experiment 100   # 100 blocks with the stakes 50, 30 and 20
python3 -m examples.attacks                # four attacks on copies of pos_chain.json
python3 -m examples.hash_demo              # Assignment 1: hash function
python3 -m examples.merkle_demo            # Assignment 1: Merkle tree
```

`examples.attacks` needs a chain with at least one confirmed transfer. It does not change the original file.

## Project structure

| Path | Purpose |
| --- | --- |
| `sha256_scratch/` | Assignment 1: SHA-256 from scratch |
| `rsa_scratch/` | RSA from scratch: modular exponentiation, Euclid, Miller-Rabin, keys, encryption |
| `signature_scratch/` | Digital signature. Imports the two libraries above |
| `blockchain/merkle.py` | Assignment 1: Merkle tree and Merkle proof |
| `blockchain/address.py` | The public key as an account address |
| `blockchain/transaction.py` | Fields, id and signatures of a transaction |
| `blockchain/utxo.py` | The set of unspent outputs and the rejection rules |
| `blockchain/wallet.py` | The wallet file and the creation of transactions |
| `blockchain/block.py` | Block header and block hash |
| `blockchain/proof_of_stake.py` | Choice of the validator, reward and block signature |
| `blockchain/verification.py` | Check of the whole chain |
| `blockchain/storage.py`, `ledger.py` | The shared file and the operations on it |
| `client.py` | Console menu and explorer |

## Asymmetric algorithm: RSA

- `n` has 512 bits. Each prime has 256 bits and passes 40 rounds of the Miller-Rabin check. `e` is 65537.
- `power_mod`, the Euclidean algorithm, the modular inverse and the prime check are in
  `rsa_scratch/numbers.py`. The built-in `pow` is not used, and a test checks this and the imports.
- Text is split into parts of 62 bytes. The byte `01` is put before each part, so every part is a number
  smaller than `n` and zero bytes at the beginning are not lost.
- A signature is `hash ** d % n`, and the check is `signature ** e % n == hash`. The hash has 256 bits, so it is
  always smaller than `n`. With a tiny `n` it would be necessary to sign `hash % n`. That is weaker, because many
  different messages have the same remainder and therefore the same signature.

## Accounts, transactions and UTXO

- The address is the full public key: `e:n` in hexadecimal. The console shows a short form, `Alice (3f9a…c21e)`.
- The name of an account is the note of its faucet transaction, so all clients see the same names.
- The file has no balances. A balance is the sum of the unspent outputs of the address.
- The transaction id is the hash of all fields except the signatures. The signature covers the same text: the
  type, the inputs, the outputs, the note and the time.
- Each input also contains the sender's address, so the check knows which public key to use.
- A transaction is checked before it enters the waiting list and again before it enters a block. The reason for a
  rejection is printed.
- A new transaction may spend an output of a transaction that is still waiting, because the order is kept.

## Proof of Stake

```
seed   = hash(previous block hash + block number) as a number
ticket = seed mod (total stake)
```

The validators are sorted by address, and the first one whose running total is greater than the ticket creates the
block. The stakes are taken from before this block. The validator signs the block hash, which is calculated from the
header without the signature, and receives 10 coins. If the wallet does not have the key, the client shows whose turn
it is.

## Verification

Verify starts with an empty UTXO set and repeats every transaction from the genesis block. It checks the numbers,
previous hashes, Merkle roots and block hashes, the validator and its signature, all transaction rules, one faucet for
each account, one reward for each block, and the total: `50 + 100 * accounts + 10 * blocks after genesis`. It prints
`Blockchain is valid` or the first error, for example `Block 9: transaction e5dcb771: wrong signature`.

## Hash algorithm

SHA-256 (FIPS 180-4), the hash function used by Bitcoin. The padding, the message schedule, the
rotations and all 64 rounds are in `sha256_scratch/sha256.py`. The blockchain imports it with
`from sha256_scratch import sha256_hex`. No cryptographic library is used, and a test checks the imports.

| Input | Result |
| --- | --- |
| empty string | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `abc` | `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad` |

Avalanche effect: `Alice -> Bob: 30` and `Alice -> Bob: 31` differ in one character, and
140 of the 256 output bits change (54.7%).

## How the Merkle tree is built

1. Hash every record. These hashes are the leaves.
2. Join the hashes in pairs (left + right, as lowercase hexadecimal text) and hash each pair.
3. If a level has an odd number of hashes, repeat the last one.
4. Continue until one hash is left. This is the Merkle root, and it is saved in the block header.

A block with one record has the hash of this record as its root.

Example with three records. The third leaf has no neighbour, so it is joined with itself:

```
                 0bdf27bf...              root
                /           \
        62af5c3c...       d50c8738...     d50c8738 = hash(2e7d2c03... + 2e7d2c03...)
         /       \           |
  ca978112... 3e23e816... 2e7d2c03...     leaves
      a           b           c           records
```

A Merkle proof is the list of neighbouring hashes from the leaf to the root, each with its side (left or
right). The check needs only the record, this list and the root from the header, not the other records.

## Changes to Assignment 1

No part of Assignment 1 had to be fixed. The header now has a validator and a signature instead of the miner and the
nonce, signed transactions replace the text records, and `mining.py` is removed.

## Known limits

- RSA with 512 bits can be broken today. Real systems use at least 2048 bits.
- There is no random padding. The same text always gives the same ciphertext, and the signature is not a standard
  scheme such as PSS.
- The private keys are saved in the wallet file without a password.
- Anyone can create many accounts and receive 100 coins for each. A faucet has no signature, so a person who can
  edit the file can also add one to the waiting list.
- A validator can try different block contents until the next choice is good for them, because the choice depends only on
  the block hash. A validator is also not punished for signing two different blocks.
- A person who has the keys of the chosen validators can write a different history. With one shared file there is no
  other copy to compare it with.
- Two clients that write at exactly the same moment can lose a change.
- Every command checks the whole chain, so a very long chain becomes slow.
- The Merkle tree repeats the last hash of an odd level, so a repeated last transaction gives the same root. The UTXO
  rules now find such a copy.

## Use of AI

Assignment 2 (code, tests, screenshots, this README and the report) was made by Claude Code. `PROMPTS.md` contains the
request, and the report repeats this statement.

## Sources

No code was copied from a website or a book. The algorithms are the standard textbook versions: SHA-256 (FIPS 180-4),
RSA, the extended Euclidean algorithm and the Miller-Rabin check.
