# Prompts

Tool: Claude Code.

## Final check and report (2026-12-20)

Prompt (in Russian): "чекни и сделай мне репорт пдф этот проект я сделал и проверь все ли норм здесь и вообще
проверь весь проект".

Result: Claude Code reviewed the project, ran the tests, corrected the interface label in `client.py`, updated
the AI section of `README.md` and this file, and wrote `report/draft.md`.

## Work on the tasks

Getting started
1. Agree on how the AI will help
Sample reply
Let’s build the project in six stages. I’ll start each stage with one question and wait for your attempt. You can ask for “pseudocode” or “show a snippet” whenever you need more help.

Task	Depends on	You can move on when…
1. SHA-256	Bytes and bit operations	Both reference hashes match and you can explain padding.
2. Merkle tree	Task 1	The reference roots match and a changed record fails its proof.
3. Blocks and storage	Tasks 1–2	Two clients can take turns using the same file.
4. Mining	Task 3	A saved block reproduces its qualifying hash after reload.
5. Verification	Tasks 1–4	You can identify the first invalid block and explain why it failed.
6. Console	Tasks 1–5	You can complete the demonstration in two terminals.
What operating system, Python version and Git version do you already have?

What the AI would do. Compare the plan with the supplied assignment, flag any missing pages and wait for your setup details.

Your next step. Share the output of python --version or python3 --version, plus git --version.
2. Set up the repository
Sample reply
Assuming you’re in the repository root in a macOS or Linux terminal, start with these commands. The first two tell us where you are before you create anything.

git status
git branch --show-current
mkdir -p tests report
python3 -m unittest discover -s tests -v
If discovery reports zero tests, you still need a test file. I’d put the hash implementation in sha256.py, import it in merkle.py and blocks.py, and keep file access in storage.py. Let mining.py and verification.py use the same header serializer. Only client.py should read menu input. Which module should own the function that converts a header to bytes?

What the AI would do. Adapt commands to your OS and check the proposed import direction for cycles.

Your next step. Pick the module, create the files and confirm the current branch before making changes.
Task 1 · SHA-256
3. Understand message padding
Sample reply
For abc, the UTF-8 bytes are 61 62 63 in hex. That’s 24 bits. Append a single 1 bit, enough zeros to reach 448 bits in the final block, then the original length as a 64-bit big-endian integer. For this input, the first added byte is 80 and the last eight bytes are 00 00 00 00 00 00 00 18. The final field records 24, even though the padded block occupies 512 bits.

A block holds 64 bytes. If the final eight bytes are reserved for the length, how much space remains for the padding marker with 55 bytes of input? What changes with 56?

What the AI would do. Compare your diagram with the byte positions and pause before answering the boundary question.

Your next step. Draw both layouts and label the original length field.
4. Check one operation
Sample reply
A logical right shift drops bits that leave the right edge. A right rotation brings those bits back on the left. Imagine eight spaces in a circle with 10000001 written around them. What do you get after rotating right by one position? Try three positions next.

What the AI would do. After your prediction, inspect the function for unbounded Python integers and ask you to try rotating the 32-bit value 1 right by one. The expected result is 0x80000000.

Your next step. Send your two predictions and the function. State whether it accepts an arbitrary width or always uses 32 bits.
5. Put the rounds together
Sample reply
I’d check one round before tracing the entire function. For example, if your code assigns a new value to a and then executes b = a, which version of a reaches b? In this update, b needs the previous value. Show me the lines that update all eight working variables.

What the AI would do. Check the order of byte conversion, message schedule indices, register updates and 32-bit arithmetic. The example above is a possible bug, not a diagnosis of your code.

Your next step. Capture the working variables immediately before and after one round. Keep the input fixed.
6. Verify the result
Sample reply
Assuming your function accepts bytes and returns lowercase hexadecimal text, put these checks in tests/test_sha256.py. Adjust the import to match your module.

import unittest
from sha256 import sha256

class HashTests(unittest.TestCase):
    def test_reference_values(self):
        cases = {
            b"": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            b"abc": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        }
        for message, expected in cases.items():
            with self.subTest(message=message):
                self.assertEqual(sha256(message), expected)

    def test_repeatability(self):
        first = sha256(b"abc")
        sha256(b"different input")
        self.assertEqual(sha256(b"abc"), first)
For the avalanche demonstration, convert both hexadecimal results to integers and compare corresponding bits using XOR. Each 1 in the result marks a changed bit. How would you count those bits?

What the AI would do. Supply fixed reference tests and explain how a call with a different input can reveal accidental shared state.

Your next step. Run the tests, implement the count and record your actual result for abc and abd.
Task 2 · Merkle tree
7. Draw the tree
Sample reply
Let A, B and C be the lowercase hexadecimal hashes of the three records. The parents are H(A + B) and H(C + C). The root hashes the concatenated parent strings in that order. If A and B each contain 64 hexadecimal characters, the parent receives 128 ASCII bytes. Decoding those strings into raw bytes first would give it only 64 bytes.

Write down the first few characters of A + B and B + A for two different leaves. Which should your tree use?

What the AI would do. Check each parent’s input, including the duplicated last leaf.

Your next step. Label the exact input to the root and compare your computed root with the assignment table.
8. Build the next level
Sample reply
Here are the level sizes I expect before padding each level.

Records	Nodes at successive levels
1	1
2	2 → 1
3	3 → 2 → 1
5	5 → 3 → 2 → 1
The five-record case needs duplication twice. If you append directly to the caller’s list, the caller may see an extra record. Can you write a test that saves a copy of the input and compares it with the original after computing the root?

What the AI would do. Trace the stopping condition and inspect where the code mutates lists.

Your next step. Write the five-record test and confirm that the original list still has five elements.
9. Verify a proof of inclusion
Sample reply
Start with the hash of record b. Its first sibling is the hash of a, on the left. Which should come first in the concatenation? Send just the expression for this first parent.

What the AI would do. Wait for your expression, then check that each path entry carries both a sibling hash and its side. Suggest changing b to B and, separately, flipping the first sibling’s side while keeping the trusted root fixed.

Your next step. Run the valid proof and both modified cases. Record the three Boolean results.
Task 3 · Blocks and shared storage
10. Review the data model
Sample reply
I’d separate the header, the body containing the ordered records, and the saved block hash. The header includes the number, time, previous hash, Merkle root, miner and nonce. The pending queue belongs outside the blocks. Don’t include the saved block hash in its own input.

One possible serialization rule is to sort header keys, use compact JSON separators and encode the result as UTF-8. Choose a stable timestamp representation and reuse the stored value on reload. Which fields in your example might change type after a JSON round trip?

What the AI would do. Distinguish the required fields from choices such as JSON key names and timestamp format.

Your next step. Compare the exact header bytes before saving and after loading.
11. Run two clients
Sample reply
Use the same absolute file path in both terminals. A client can refresh when it processes the next command.

Step	Command	What to check
1	Miner1 adds a record	The file contains one waiting record.
2	Miner2 shows waiting records	The record from Miner1 appears.
3	Miner2 mines	The new block contains the reward and the record.
4	Miner1 selects Verify	Miner1 reads the new block and verifies it.
5	Miner1 shows waiting records	The queue is empty.
What the AI would do. Review whether both clients reload before acting and save after each change.

Your next step. Run the sequence in order and note the first unexpected result.
Task 4 · Mining
12. Plan the loop
Sample reply
Suppose Miner1 has two pending records. Sketch the candidate block with the reward first. Keep the record order and timestamp fixed during the search. Start the nonce at zero. Which header field changes on each attempt, and which tree calculation can you reuse?

What the AI would do. Check that an empty queue still produces a reward-only block and that the queue is cleared only as part of saving the successful update.

Your next step. Write the loop and show where the winning nonce is stored.
13. Debug mining
Sample reply
If your log shows different nonces but identical serialized header bytes, check when you build those bytes. You might be changing the number after serialization. Reload the winning block, serialize its stored header again and compare the resulting hash with the saved one.

Two leading hexadecimal zeros represent eight zero bits. Under the usual uniform-output model, each attempt succeeds with probability 1/256. The average is 256 attempts, but no specific run has to take exactly 256.

What the AI would do. Compare the nonce used for hashing with the one saved and check whether the counter advances before the winning block is stored.

Your next step. Share three consecutive attempts and the reloaded block’s verification result.
Task 5 · Verification
14. Make a verification checklist
Sample reply
I’d check each block in chain order and stop at the first failure. Here’s one consistent order within a block. The number 4 is an example.

Check	Compare	Example message
Number	Stored number against the expected sequence	Block 4 has the wrong number
Link	Previous hash against the preceding block’s hash	Block 4 has a broken link
Records	Recomputed Merkle root against the header	Block 4 has the wrong Merkle root
Header	Recomputed header hash against the saved hash	Block 4 has the wrong block hash
Work	Verified hash prefix against 00	Block 4 has invalid proof of work
For the genesis block, check your chosen representation of “no previous block” and skip the mining prefix rule. If you change just one record, which check should catch it first?

What the AI would do. Trace the first failure and distinguish errors in records from errors in the header.

Your next step. Write one message per check and confirm the reported block number helps locate the bad data.
15. Ask for tests for your function
Sample reply
Please share your exact return type and a small valid fixture. Here is how I’d isolate a record change if verify(chain) returns a message and each block has a list of strings under records. This draft assumes a fixture with at least two blocks and a nonempty final block.

from copy import deepcopy
import unittest
from verification import verify
from tests.fixtures import valid_chain

class ChainTests(unittest.TestCase):
    def test_valid_chain(self):
        self.assertEqual(verify(deepcopy(valid_chain)), "Blockchain is valid")

    def test_changed_record(self):
        chain = deepcopy(valid_chain)
        chain[-1]["records"][0] += "!"
        self.assertIn("merkle", verify(chain).lower())
For the remaining cases, start from a fresh copy each time. Change only the final block number for the sequence test, only its previous hash for the link test, or only the saved hash for the header test. For the work test, choose a final non-genesis header whose recomputed hash lacks the prefix, then save that matching hash. Otherwise the header check may fail first.

What the AI would do. Adapt all six cases to the real fixture, return format and check order once available. For a file-based verifier, use a temporary directory.

Your next step. Provide a small fixture and the expected error format. Keep the live chain untouched.
Task 6 · Console client
16. Get a menu skeleton
Sample reply
Here’s a starting point. You’ll replace each TODO with a call to your own module. The initial block count is a placeholder until you connect storage.

def menu(author, miner, path):
    commands = {
        "1": "Add a record",
        "2": "Show waiting records",
        "3": "Mine",
        "4": "Verify",
        "5": "Show blocks and block details",
        "6": "Check a record with a Merkle proof",
        "0": "Exit",
    }
    while True:
        # TODO: load state from path and calculate the block count.
        count = "?"
        print(f"My Blockchain | author: {author} | interface: automatic")
        print(f"Miner: {miner} | file: {path} | blocks: {count}")
        for key, label in commands.items():
            print(f"{key}. {label}")
        choice = input("> ").strip()
        if choice == "0":
            return
        if choice not in commands:
            print("Unknown command")
            continue
        # TODO: refresh state from path before dispatching the command.
        if choice == "1":
            pass  # TODO: add_record(state, text), then save.
        elif choice == "2":
            pass  # TODO: show_waiting(state)
        elif choice == "3":
            pass  # TODO: mine(state, miner), then save.
        elif choice == "4":
            pass  # TODO: print(verify(state))
        elif choice == "5":
            pass  # TODO: show_blocks(state, optional_block_number)
        elif choice == "6":
            pass  # TODO: check_proof(state, block_number, record_index)
        print("Command not connected yet")  # Remove as handlers go live.
What the AI would do. Supply the input loop and command labels while leaving storage and business logic for you.

Your next step. Connect command 2 first. Replace the placeholder message for that command and confirm it reads the same queue as the other client.
17. Check the connections
Sample reply
Try these three sequences on a test file. The expected behavior assumes the client asks for a block number or record index after the menu choice.

Input	Expected behavior
Blank input, then 0	Explain the invalid choice, return to the menu and exit cleanly.
5, then a nonexistent block number	Report that the block was not found and keep the program running.
6, then a valid block and index −1	Reject the index before Python can select the last record.
What the AI would do. Inspect each handler for input validation, fresh reads and saves after mutations.

Your next step. Paste the first failing input sequence and the relevant handler.
End-to-end demonstration
18. Investigate a mismatch
Sample reply
Suppose Miner1 saves a record but Miner2 shows an empty queue. The first mismatch is already visible before mining. My first hypothesis is that the two terminals resolve a relative path to different files. Print the absolute path in both windows. Do the paths match?

What the AI would do. Wait for the two paths before suggesting changes. With a real log, start at the earliest observed mismatch.

Your next step. Share the two paths with private folder names removed if necessary.
Project and report
19. Review the README and repository
Sample reply
Send the file tree and the exact commands you used in each terminal. I’ll check whether a new reader can follow them from a clean checkout. One sentence you can use in the README is “This is an unaudited learning project. Never use it for real money or real data.”

If the instructions say “open another terminal,” include the working directory and shared file path for that terminal. Otherwise a reader may accidentally create a second chain.

What the AI would do. Compare the documented commands with the entry point, dependencies and test layout. Flag any command whose result is unknown.

Your next step. Follow your README in a clean folder and save the actual output.
20. Prepare the report in English
Sample reply
I’ll need the repository URL, branch, full commit hash, commit history, source with line numbers, your contribution notes and real screenshots. We can start with this outline for report/draft.md while you gather them.

1. First page — contribution statement in your own words.
2. Repository — URL, branch, full submitted commit hash and commits with authors.
3. Contributions — one row per task listing your work, help received and related commits.
4. Demonstration — screenshots with captions identifying commands and results.
5. Tasks 1–6 — one 5–20 line snippet per task, file and line numbers, authorship, tool use and a 3–6 sentence explanation.
6. Last page — repeat the first contribution statement exactly.
Let’s start with Task 1. Which lines show how your code preserves the original message length during padding? Explain what would happen if you stored the padded length instead.

What the AI would do. Wait for your explanation, then help edit it into clear English while keeping your description of who did the work accurate.

Your next step. Supply the selected lines from the submitted version and your own explanation.
21. Check the submission package
Sample reply
With only a prompt guide, I can list the evidence needed. I can’t verify the submission yet.

Requirement	Evidence	What to fix or provide
Repository and revision	No evidence	Share the public URL, branch and full commit hash.
Program and tests	No evidence	Provide the project tree and actual test output.
README and PROMPTS.md	No evidence	Share the two files from the submitted revision.
Demonstration	No evidence	Provide screenshots of the two clients and both verification outcomes.
Contributions and explanations	No evidence	Provide the report with both statements and all six task sections.
What the AI would do. Mark each item Verified, Issue found or No evidence as materials become available. Compare the report’s commit hash with the public branch.

Your next step. Check the full hash before exporting the report and confirm the LMS submission status after uploading.
Preparing for the defense
22. Practice answering questions
Sample reply
Please open both clients. Add a record in the first window and show it in the second. Before you run the second command, tell me what you expect to see and which part of your code makes that possible.

What the AI would do. Wait for the demonstration, give feedback on the explanation and ask one question per task, one at a time. Finish by selecting three review topics based on your answers.

Your next step. Demonstrate the workflow and point to the function responsible for reading the shared state.
23. Practice adding a feature in 20 minutes
Sample reply
Add a command that counts mined blocks by miner. Exclude the genesis block. Treat names as case-sensitive and display them alphabetically. The command must leave the file unchanged.

Example 1. If the only block is the genesis block, display “No mined blocks.”

Example 2. If Miner2, Miner1 and Miner2 mined the next three blocks, display Miner1 with 1 and Miner2 with 2.

Start your 20-minute timer when you’re ready. Send the change and both results when you finish.

What the AI would do. Evaluate the feature’s behavior separately from your explanation of the code.

Your next step. Implement the command and explain how you kept the genesis block out of the counts.
When you get stuck
24. Ask for a small hint
Sample reply
If the last line says TypeError: list indices must be integers or slices, not str, Python received a text key where it expected a list position. Assuming the failing expression is state["blocks"], print type(state) immediately before that line. What does it show?

What the AI would do. Use the actual traceback to choose one observation that narrows the problem. The error above is an example.

Your next step. Send the printed type and the failing line before changing the loader.
25. Check whether you understand a suggested snippet
Sample reply
Suppose this is the snippet you received. Before running it, predict exactly what it prints. What does each variable hold after the second iteration?

names = ["Miner2", "Miner1", "Miner2"]
counts = {}
for name in names:
    counts[name] = counts.get(name, 0) + 1
print(counts)
What the