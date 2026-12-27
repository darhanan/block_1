"""The demonstration scenario with two real client processes and one file."""

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent


class Client:
    """A running client. send() gives it lines and returns the answer up to the next menu."""

    def __init__(self, name, path, wallet):
        self.process = subprocess.Popen(
            [sys.executable, "-u", "client.py", name, "--file", path, "--wallet", wallet],
            cwd=PROJECT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.start_text = self.read_answer()

    def read_answer(self):
        text = ""
        while not text.endswith("Choose: "):
            character = self.process.stdout.read(1)
            if not character:
                raise AssertionError(f"the client stopped: {text}")
            text += character
        return text

    def send(self, *lines):
        self.process.stdin.write("\n".join(lines) + "\n")
        self.process.stdin.flush()
        return self.read_answer()

    def close(self):
        if self.process.poll() is None:
            self.process.stdin.write("0\n")
            self.process.stdin.flush()
        self.process.wait(timeout=10)
        self.process.stdin.close()
        self.process.stdout.close()


class ClientTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "chain.json")
        self.wallet = os.path.join(folder.name, "wallet.json")

    def start(self, name):
        client = Client(name, self.path, self.wallet)
        self.addCleanup(client.close)
        return client

    def assertBalance(self, client, name, available, locked):
        self.assertRegex(client.send("2"), rf"{name} \(\w+…\w+\) +{available} +{locked} ")

    def test_demonstration_scenario(self):
        first, second = self.start("Client1"), self.start("Client2")
        self.assertBalance(second, "Victor", 0, 50)

        first.send("1", "Alice")
        second.send("1", "Bob")
        self.assertIn("New block created", first.send("7"))
        for name, available, locked in (("Alice", 100, 0), ("Bob", 100, 0), ("Victor", 10, 50)):
            self.assertBalance(second, name, available, locked)

        answer = first.send("3", "Alice", "Bob", "30", "for lunch")
        transaction = re.search("ID: ([0-9a-f]{64})", answer)[1]
        self.assertIn("status : waiting", second.send("10", transaction))
        second.send("7")
        self.assertIn("status : confirmed in block 2", first.send("10", transaction[:12]))
        for name, available, locked in (("Alice", 70, 0), ("Bob", 130, 0), ("Victor", 20, 50)):
            self.assertBalance(first, name, available, locked)

        self.assertIn("Rejected: not enough coins", first.send("3", "Alice", "Bob", "500", ""))
        first.send("4", "Bob", "50")
        first.send("7")
        self.assertIn("Rejected: not enough coins", first.send("3", "Bob", "Alice", "130", ""))

        validators = set()
        for _ in range(60):  # the chance that one of them is never chosen is about 1 in 2 ** 59
            validators.add(re.search(r"validator     : (\w+)", second.send("7"))[1])
            if validators == {"Victor", "Bob"}:
                break
        self.assertEqual(validators, {"Victor", "Bob"})
        self.assertIn("Blockchain is valid", second.send("8"))

        history = second.send("11", "Alice")
        self.assertRegex(history, r"Available: 70 +Locked: 0")
        self.assertRegex(history, r"1 +faucet +- +\+100")
        self.assertRegex(history, r"2 +transfer +to Bob +-30")
        self.assertIn("OK: the transaction belongs to block 2", first.send("12", "2", "1"))
        self.assertIn("for lunch", first.send("9", "2"))

    def test_unstake(self):
        client = self.start("Client1")
        self.assertIn("nobody would have locked coins", client.send("5", "Victor", "0"))

    def test_wrong_input_does_not_stop_the_client(self):
        client = self.start("Client1")
        self.assertIn("choose a number", client.send("99"))
        self.assertIn("name is empty", client.send("1", " "))
        self.assertIn("no account", client.send("3", "Nobody"))
        self.assertIn("whole number", client.send("4", "Victor", "1.5"))
        self.assertIn("no transaction", client.send("10", "zz"))
        self.assertIn("from 0 to 0", client.send("12", "-1"))

    def test_damaged_chain_is_reported(self):
        client = self.start("Client1")
        chain = json.loads(Path(self.path).read_text(encoding="utf-8"))
        chain["blocks"][0]["transactions"][0]["outputs"][0]["amount"] = 5000
        Path(self.path).write_text(json.dumps(chain), encoding="utf-8")
        for command in ("8", "2", "7"):
            self.assertIn("Block 0: wrong Merkle root", client.send(command))


class NoLibrariesTest(unittest.TestCase):
    ALLOWED = {
        "argparse", "datetime", "json", "os", "random",
        "blockchain", "rsa_scratch", "sha256_scratch", "signature_scratch",
    }

    def source_trees(self):
        files = [PROJECT / "client.py"]
        for folder in ("blockchain", "rsa_scratch", "sha256_scratch", "signature_scratch"):
            files += (PROJECT / folder).glob("*.py")
        self.assertGreater(len(files), 12)
        return [(file, ast.parse(file.read_text(encoding="utf-8"))) for file in files]

    def test_only_allowed_imports(self):
        for file, tree in self.source_trees():
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    names = [node.module]
                for name in names:
                    with self.subTest(file=file.name, name=name):
                        self.assertIn(name.split(".")[0], self.ALLOWED)

    def test_no_forbidden_functions(self):
        for file, tree in self.source_trees():
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    with self.subTest(file=file.name, line=node.lineno):
                        self.assertNotIn(node.func.id, {"pow", "hash"})


if __name__ == "__main__":
    unittest.main()
