"""Show every hash call in a tree of three records, then change one record.

Run from the project folder: python3 -m examples.merkle_demo
"""

from blockchain.merkle import build_levels


def short(hash_text):
    return hash_text[:8] + "..."


def show_tree(records):
    levels = build_levels(records)
    for record, leaf in zip(records, levels[0]):
        print(f"  leaf : hash({record!r}) = {short(leaf)}")
    for number in range(1, len(levels)):
        below = levels[number - 1]
        for i, result in enumerate(levels[number]):
            left = below[2 * i]
            repeated = 2 * i + 1 >= len(below)
            right = left if repeated else below[2 * i + 1]
            note = "   <- last hash repeated" if repeated else ""
            print(f"  up {number} : hash({short(left)} + {short(right)}) = {short(result)}{note}")
    print("  root :", levels[-1][0])


if __name__ == "__main__":
    print("Records a, b, c")
    show_tree(["a", "b", "c"])
    print("\nRecords a, b, X (only the last record changed)")
    show_tree(["a", "b", "X"])
