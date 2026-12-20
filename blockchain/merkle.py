"""Merkle tree of the records of one block."""

from sha256_scratch import sha256_hex


def build_levels(records):
    """Return all levels of the tree: levels[0] are the leaves, levels[-1] is [root]."""
    if not records:
        raise ValueError("a Merkle tree needs at least one record")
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


def merkle_root(records):
    return build_levels(records)[-1][0]


def build_proof(records, index):
    """Return the neighbours from the leaf up to the root as (side, hash) pairs."""
    if not 0 <= index < len(records):
        raise IndexError("no record with this number")
    proof = []
    for level in build_levels(records)[:-1]:
        if index % 2 == 1:
            proof.append(("left", level[index - 1]))
        elif index + 1 < len(level):
            proof.append(("right", level[index + 1]))
        else:
            proof.append(("right", level[index]))  # repeated last hash
        index //= 2  # position of the parent on the next level
    return proof


def apply_proof(record, proof):
    """Calculate the root from one record and its proof, without the other records."""
    current = sha256_hex(record)
    for side, neighbour in proof:
        if side == "left":
            current = sha256_hex(neighbour + current)
        else:
            current = sha256_hex(current + neighbour)
    return current


def check_proof(record, proof, root):
    return apply_proof(record, proof) == root
