"""Mining: simple Proof of Work with two hexadecimal zeros."""

from .block import block_hash, create_block
from .storage import load_chain, save_chain

REQUIRED_PREFIX = "00"
REWARD = 50


def proof_of_work(block):
    """Increase the nonce from 0 until the hash of the header starts with 00."""
    header = block["header"]
    header["nonce"] = 0
    block["hash"] = block_hash(header)
    while not block["hash"].startswith(REQUIRED_PREFIX):
        header["nonce"] += 1
        block["hash"] = block_hash(header)


def mine_block(path, miner):
    """Put the reward and all waiting records into the next block and save it."""
    chain = load_chain(path)
    if not chain["blocks"]:
        raise ValueError("the file has no genesis block")
    previous = chain["blocks"][-1]
    records = [f"reward -> {miner}: {REWARD}"] + chain["waiting"]
    block = create_block(previous["header"]["number"] + 1, previous["hash"], miner, records)
    proof_of_work(block)
    chain["blocks"].append(block)
    chain["waiting"] = []
    save_chain(path, chain)
    return block
