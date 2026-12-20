import unittest

from blockchain.merkle import build_levels, build_proof, check_proof, merkle_root
from sha256_scratch import sha256_hex


class MerkleTreeTest(unittest.TestCase):
    def test_values_from_the_assignment(self):
        self.assertEqual(
            merkle_root(["a", "b"]),
            "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da",
        )
        self.assertEqual(
            merkle_root(["a", "b", "c"]),
            "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38",
        )

    def test_one_record_is_its_own_root(self):
        self.assertEqual(merkle_root(["a"]), sha256_hex("a"))

    def test_no_records(self):
        with self.assertRaises(ValueError):
            merkle_root([])

    def test_odd_level_repeats_the_last_hash(self):
        leaves, pairs, _ = build_levels(["a", "b", "c"])
        self.assertEqual(len(leaves), 3)
        self.assertEqual(pairs[1], sha256_hex(leaves[2] + leaves[2]))

    def test_odd_number_on_an_upper_level(self):
        # 5 leaves -> 3 hashes -> 2 hashes -> root: two levels are odd.
        levels = build_levels(list("abcde"))
        self.assertEqual([len(level) for level in levels], [5, 3, 2, 1])
        self.assertEqual(levels[2][1], sha256_hex(levels[1][2] + levels[1][2]))

    def test_changed_record_changes_only_its_branch(self):
        before = build_levels(["a", "b", "c", "d"])
        after = build_levels(["a", "b", "c", "X"])
        self.assertEqual(before[1][0], after[1][0])
        self.assertNotEqual(before[1][1], after[1][1])
        self.assertNotEqual(before[2], after[2])

    def test_known_limit_repeated_last_record_gives_the_same_root(self):
        self.assertEqual(merkle_root(["a", "b", "c"]), merkle_root(["a", "b", "c", "c"]))

    def test_order_of_records_matters(self):
        self.assertNotEqual(merkle_root(["a", "b"]), merkle_root(["b", "a"]))


class MerkleProofTest(unittest.TestCase):
    def test_every_record_in_trees_of_different_sizes(self):
        for size in range(1, 10):
            records = [f"record {i}" for i in range(size)]
            root = merkle_root(records)
            for index, record in enumerate(records):
                with self.subTest(size=size, index=index):
                    proof = build_proof(records, index)
                    self.assertTrue(check_proof(record, proof, root))
                    self.assertFalse(check_proof("fake", proof, root))

    def test_changed_proof_fails(self):
        records = ["a", "b", "c"]
        side, _ = build_proof(records, 0)[0]
        bad_proof = [(side, sha256_hex("fake"))] + build_proof(records, 0)[1:]
        self.assertFalse(check_proof("a", bad_proof, merkle_root(records)))

    def test_wrong_index(self):
        for index in (-1, 2):
            with self.subTest(index=index), self.assertRaises(IndexError):
                build_proof(["a", "b"], index)


if __name__ == "__main__":
    unittest.main()
