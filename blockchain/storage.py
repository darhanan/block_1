"""The shared JSON file with the blocks and the waiting records."""

import json
import os

from .block import create_genesis_block


class StorageError(Exception):
    """The file exists but is not a blockchain file."""


def load_chain(path):
    """Read the file. A missing file is created together with the genesis block."""
    if not os.path.exists(path):
        chain = {"blocks": [create_genesis_block()], "waiting": []}
        save_chain(path, chain)
        return chain
    try:
        with open(path, encoding="utf-8") as file:
            chain = json.load(file)
    except ValueError as error:
        raise StorageError(f"{path} is not valid JSON: {error}") from error
    if (
        not isinstance(chain, dict)
        or not isinstance(chain.get("blocks"), list)
        or not isinstance(chain.get("waiting"), list)
    ):
        raise StorageError(f"{path} must contain the lists 'blocks' and 'waiting'")
    return chain


def save_chain(path, chain):
    """Write a temporary file first, so another client never reads half a file."""
    temporary = f"{path}.{os.getpid()}.tmp"
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(chain, file, indent=2, ensure_ascii=False)
        file.write("\n")
    os.replace(temporary, path)


def add_record(path, record):
    """Put a record on the waiting list and save the file."""
    record = record.strip()
    if not record:
        raise ValueError("the record is empty")
    chain = load_chain(path)
    chain["waiting"].append(record)
    save_chain(path, chain)
