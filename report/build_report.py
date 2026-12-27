"""Build report/report-2.pdf from report/draft-2.md.

Run from the project folder after the last commit was pushed: python3 report/build_report.py
Add --preview to build the PDF before the push. The script needs Google Chrome (macOS).
It inserts the last commit and the list of commits, and it stops if a code snippet in the
draft is different from the same lines in that commit.
"""

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPORT = Path(__file__).resolve().parent
PROJECT = REPORT.parent
BRANCH = "assignment-2"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SNIPPET = re.compile(r"\*\*Code snippet:\*\* `([^`]+)`, lines (\d+)-(\d+)\n\n```python\n(.*?)\n```", re.S)
STYLE = """
@page { size: A4; margin: 18mm 17mm; }
body { font: 10.5pt/1.45 Helvetica, Arial, sans-serif; color: #1a1a1a; }
h1 { font-size: 20pt; margin: 0 0 4pt; }
h2 { font-size: 15pt; border-bottom: 1.5pt solid #2a5db0; padding-bottom: 3pt; margin-top: 20pt; }
h3 { font-size: 12.5pt; margin-top: 18pt; }
h2, h3 { break-after: avoid; }
code, pre { font-family: Menlo, monospace; font-size: 8.5pt; }
pre { background: #f4f5f7; padding: 7pt; white-space: pre-wrap; break-inside: avoid; }
table { border-collapse: collapse; width: 100%; }
td, th { border: 0.5pt solid #b5bcc6; padding: 4pt 6pt; text-align: left; vertical-align: top; }
tr { break-inside: avoid; }
img { display: block; max-width: 100%; max-height: 215mm; margin: 4pt auto 12pt; }
.before-image, p:has(+ pre) { break-after: avoid; }
"""


def git(*arguments):
    result = subprocess.run(["git", *arguments], cwd=PROJECT, capture_output=True, text=True, check=True)
    return result.stdout.rstrip("\n")


def check_snippets(text, commit):
    snippets = SNIPPET.findall(text)
    if len(snippets) != 7:
        sys.exit(f"Expected 7 code snippets, found {len(snippets)}")
    for path, first, last, code in snippets:
        lines = git("show", f"{commit}:{path}").split("\n")[int(first) - 1:int(last)]
        if "\n".join(lines) != code:
            sys.exit(f"The snippet {path}, lines {first}-{last} is different from the commit")


def inline(text):
    """Convert bold text, code and links inside one paragraph."""
    parts = re.split(r"`([^`]+)`", text)
    for i, part in enumerate(parts):
        part = html.escape(part)
        if i % 2:
            parts[i] = f"<code>{part}</code>"
        else:
            parts[i] = re.sub(r"(https://\S+)", r'<a href="\1">\1</a>', part)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", "".join(parts))


def table(lines):
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]
    result = "<table>"
    for number, row in enumerate(rows):
        if number != 1:  # row 1 is the | --- | line
            tag = "th" if number == 0 else "td"
            result += "<tr>" + "".join(f"<{tag}>{inline(cell)}</{tag}>" for cell in row) + "</tr>"
    return result + "</table>"


def to_html(text):
    """Convert the small part of Markdown that the draft uses."""
    result = []
    for part in re.split(r"(```.*?\n```)", text, flags=re.S):
        if part.startswith("```"):
            code = part.split("\n", 1)[1].rsplit("\n", 1)[0]
            result.append(f"<pre>{html.escape(code)}</pre>")
            continue
        blocks = [block.strip("\n") for block in re.split(r"\n\s*\n", part) if block.strip()]
        for i, block in enumerate(blocks):
            image = re.fullmatch(r"!\[(.*?)\]\((.*?)\)", block)
            heading = re.fullmatch(r"(#+) (.*)", block)
            if image:
                source = (REPORT / image[2]).resolve(strict=True).as_uri()
                result.append(f'<img alt="{html.escape(image[1])}" src="{source}">')
            elif heading:
                level = len(heading[1])
                result.append(f"<h{level}>{inline(heading[2])}</h{level}>")
            elif block.startswith("|"):
                result.append(table(block.split("\n")))
            elif block.startswith("- "):
                items = "".join(f"<li>{inline(line[2:])}</li>" for line in block.split("\n"))
                result.append(f"<ul>{items}</ul>")
            else:
                keep = i + 1 < len(blocks) and blocks[i + 1].startswith("![")
                result.append(f'<p{" class=before-image" if keep else ""}>{inline(block)}</p>')
    return "\n".join(result)


def main():
    commit = git("rev-parse", "HEAD")
    if "--preview" not in sys.argv:
        if git("status", "--porcelain"):
            sys.exit("Commit your changes first")
        remote = git("ls-remote", "origin", f"refs/heads/{BRANCH}").split("\t")[0]
        if remote != commit:
            sys.exit(f"Push the last commit to the branch {BRANCH} first")
    text = (REPORT / "draft-2.md").read_text(encoding="utf-8")
    check_snippets(text, commit)
    text = text.replace("{{LAST_COMMIT}}", commit)
    text = text.replace("{{SHORTLOG}}", git("shortlog", "-sn", "HEAD"))
    text = text.replace("{{LOG}}", git("log", "--oneline", "--no-decorate"))
    page = f'<!DOCTYPE html><meta charset="utf-8"><title>Assignment 2 report</title><style>{STYLE}</style>{to_html(text)}'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        source = Path(folder, "report.html")
        source.write_text(page, encoding="utf-8")
        subprocess.run(
            [CHROME, "--headless", f"--user-data-dir={folder}/profile", "--no-pdf-header-footer",
             f"--print-to-pdf={REPORT / 'report-2.pdf'}", source.as_uri()],
            check=True, capture_output=True, timeout=90,
        )
    print(f"Built report/report-2.pdf for commit {commit}")


if __name__ == "__main__":
    main()
