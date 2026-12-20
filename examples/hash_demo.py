"""Show the test values, one traced round and the avalanche effect.

Run from the project folder: python3 -m examples.hash_demo
"""

from sha256_scratch import count_different_bits, sha256_hex
from sha256_scratch.sha256 import (
    INITIAL_STATE, ROUND_CONSTANTS, compression_round, expand_block, pad_message,
)


def show_test_values():
    print("--- Published test values ---")
    print("empty string:", sha256_hex(""))
    print("abc         :", sha256_hex("abc"))


def trace_first_round(text):
    print(f"\n--- First round for {text!r} ---")
    padded = pad_message(text.encode("utf-8"))
    print("padded message:", padded.hex(" ", 4))
    words = expand_block(padded[:64])
    after = compression_round(INITIAL_STATE, words[0], ROUND_CONSTANTS[0])
    print(f"W[0] = {words[0]:08x}   K[0] = {ROUND_CONSTANTS[0]:08x}")
    for name, old, new in zip("abcdefgh", INITIAL_STATE, after):
        print(f"{name}: {old:08x} -> {new:08x}")


def show_avalanche(first, second):
    print("\n--- Avalanche effect ---")
    hash_1, hash_2 = sha256_hex(first), sha256_hex(second)
    print(f"{first!r}: {hash_1}")
    print(f"{second!r}: {hash_2}")
    changed = count_different_bits(hash_1, hash_2)
    print(f"changed bits: {changed} of 256 ({changed / 256:.1%})")


if __name__ == "__main__":
    show_test_values()
    trace_first_round("abc")
    show_avalanche("Alice -> Bob: 30", "Alice -> Bob: 31")
