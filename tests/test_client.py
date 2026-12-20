"""The demonstration scenario with two real client processes and one file."""

import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent


class Client:
    """A running client. send() gives it one line and returns the answer up to the next question."""

    def __init__(self, miner, path):
        self.process = subprocess.Popen(
            [sys.executable, "-u", "client.py", miner, "--file", path],
            cwd=PROJECT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.start_text = self.read_until("Choose: ")

    def read_until(self, ending):
        text = ""
        while not text.endswith(ending):
            character = self.process.stdout.read(1)
            if not character:
                raise AssertionError(f"the client stopped: {text}")
            text += character
        return text

    def send(self, line, ending="Choose: "):
        self.process.stdin.write(line + "\n")
        self.process.stdin.flush()
        return self.read_until(ending)

    def add(self, record):
        self.send("1", "30): ")
        return self.send(record)

    def close(self):
        if self.process.poll() is None:
            self.process.stdin.write("0\n")
            self.process.stdin.flush()
        self.process.wait(timeout=10)
        self.process.stdin.close()
        self.process.stdout.close()


class TwoClientsTest(unittest.TestCase):
    def test_demonstration_scenario(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "chain.json")
            first = Client("Miner1", path)
            self.addCleanup(first.close)
            second = Client("Miner2", path)
            self.addCleanup(second.close)
            self.assertIn("blocks: 1", second.start_text)

            for record in ("Alice -> Bob: 30", "Bob -> Carol: 10", "Carol -> Alice: 5"):
                first.add(record)
            self.assertIn("Waiting records: 3", second.send("2"))
            self.assertIn("block number : 1", first.send("3"))
            self.assertIn("Blockchain is valid", second.send("4"))

            second.add("Bob -> Alice: 7")
            self.assertIn("block number : 2", second.send("3"))
            self.assertIn("Blockchain is valid", first.send("4"))

            first.send("6", "(0-2): ")
            first.send("1", "Record number: ")
            first.send("1", "saved record): ")
            self.assertIn("OK: the record belongs to block 1", first.send(""))
            first.send("6", "(0-2): ")
            first.send("1", "Record number: ")
            first.send("1", "saved record): ")
            self.assertIn("FAILED", first.send("Alice -> Bob: 3000"))

            chain = json.loads(Path(path).read_text(encoding="utf-8"))
            chain["blocks"][1]["records"][1] = "Alice -> Bob: 3000"
            Path(path).write_text(json.dumps(chain), encoding="utf-8")
            for client in (first, second):
                self.assertIn("Block 1: wrong Merkle root", client.send("4"))

    def test_wrong_input_does_not_stop_the_client(self):
        with tempfile.TemporaryDirectory() as folder:
            client = Client("Miner1", os.path.join(folder, "chain.json"))
            self.addCleanup(client.close)
            self.assertIn("choose a number", client.send("9"))
            self.assertIn("Error: the record is empty", client.add(" "))
            client.send("6", "(0-0): ")
            self.assertIn("Please enter a number", client.send("-1"))


class NoLibrariesTest(unittest.TestCase):
    def test_only_allowed_imports(self):
        allowed = {"argparse", "datetime", "json", "os", "blockchain", "sha256_scratch"}
        files = [PROJECT / "client.py"]
        for folder in ("blockchain", "sha256_scratch"):
            files += (PROJECT / folder).glob("*.py")
        self.assertGreater(len(files), 5)
        for file in files:
            for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
                names = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    names = [node.module]
                for name in names:
                    with self.subTest(file=file.name, name=name):
                        self.assertIn(name.split(".")[0], allowed)


if __name__ == "__main__":
    unittest.main()
