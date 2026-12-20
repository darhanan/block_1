# My Blockchain: hash, Merkle tree and simple Proof of Work

Blockchain Technologies 1, Assignment 1. A small blockchain that is mined like Bitcoin and runs as a
console program on one computer. It is written in Python and uses only the standard library.

> **Warning: learning project only.** The code is simplified and has not been audited.
> Never use it for real data or real money.

## How to run

You need Python 3.9 or newer. There is nothing to install. Open two terminal windows in the project folder:

```
python3 client.py Miner1
python3 client.py Miner2
```

Both clients use `chain.json` in the current folder. The file is created with the genesis block on the
first start. Use `--file other.json` to choose another file, and delete the file to start again.

Tests and demos:

```
python3 -m unittest                # all tests
python3 -m examples.hash_demo      # test values, one traced round, avalanche effect
python3 -m examples.merkle_demo    # every hash call in a tree of three records
```

## Project structure

| Path | Purpose |
| --- | --- |
| `sha256_scratch/` | The hash library: SHA-256 from scratch. It knows nothing about the blockchain |
| `blockchain/merkle.py` | Merkle tree and Merkle proof |
| `blockchain/block.py` | Block header, block hash, genesis block |
| `blockchain/storage.py` | The shared JSON file: blocks and waiting records |
| `blockchain/mining.py` | Reward record and Proof of Work |
| `blockchain/verification.py` | Check of the whole chain |
| `client.py` | Console menu |
| `examples/` | Demos for the hash function and the Merkle tree |
| `tests/` | Unit tests and the demonstration scenario with two real clients |
| `report/` | Draft of the report, screenshots and the script that builds the PDF |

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

## Blocks, mining and verification

- **Header:** `number`, `time`, `previous_hash`, `merkle_root`, `miner`, `nonce`.
  The block hash is the hash of the header, written as JSON with sorted keys.
- **Mining:** the reward record goes first, then all waiting records. The nonce starts at 0 and grows by 1
  until the block hash starts with `00`. This takes about 256 attempts on average.
- **Verification**, for every block from the genesis block: the block number and the previous hash, the
  Merkle root, the block hash, and the `00` rule (except for the genesis block). The program prints
  `Blockchain is valid` or the first error, for example `Block 4: wrong Merkle root`.

## Known limits

- There are no signatures or balances. Anyone can add any record.
- If someone changes an old record and mines that block and all later blocks again, Verify does not notice.
  With two zeros this takes a few seconds. In Bitcoin it would need more computing power than the rest of
  the network. `tests/test_verification.py` shows this case.
- Repeating the last hash has a known weakness: the records `a, b, c` and `a, b, c, c` have the same Merkle
  root. Someone can therefore repeat the last record of an odd block in the file, and Verify does not
  notice. Early versions of Bitcoin had the same problem (CVE-2012-2459).
- Two clients that write at exactly the same moment can lose a change. The assignment does not require
  this case.
- The waiting records are not protected by a hash until they are mined.
- The hash function is much slower than a library version because it is plain Python.

## Use of AI

The AI tool is Claude Code. The project was written together with it: it explained the steps, generated part
of the code and drafted the report. `PROMPTS.md` records the topics, and the report says who did what in
each task.