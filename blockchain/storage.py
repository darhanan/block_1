"""The shared JSON file with the blocks and the waiting transactions."""

import json
import os


class StorageError(Exception):
    """The file is missing or it is not a blockchain file."""


def load_chain(path):
    try:
        with open(path, encoding="utf-8") as file:
            chain = json.load(file)
    except FileNotFoundError as error:
        raise StorageError(f"{path} does not exist") from error
    except ValueError as error:
        raise StorageError(f"{path} is not valid JSON: {error}") from error
    if (
        not isinstance(chain, dict)
        or not isinstance(chain.get("blocks"), list)
        or not isinstance(chain.get("waiting"), list)
    ):
        raise StorageError(f"{path} must contain the lists 'blocks' and 'waiting'")
    return chain


def save_json(path, data):
    """Write a temporary file first, so another client never reads half a file."""
    temporary = f"{path}.{os.getpid()}.tmp"
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
        file.write("\n")
    os.replace(temporary, path)
