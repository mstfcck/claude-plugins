#!/usr/bin/env python3
"""One format for every Markdown and LICENSE file. Python 3.11+, stdlib only.

  style.py            fix the files
  style.py --check    list what is wrong and change nothing

The rules are in CONTRIBUTING.md. Only layout changes: never words, and nothing inside code blocks.
"""
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FENCE = re.compile(r"\s*(`{3,}|~{3,})(.*)$")
HEADING = re.compile(r"#{1,6} ")
# As in CommonMark, only a list that starts with 1 can follow a paragraph without a blank line.
LIST = re.compile(r"\s*(?:[-*+]|\d+[.)]) ")
LIST_AFTER_TEXT = re.compile(r"\s*(?:[-*+]|1[.)]) ")
TABLE_RULE = re.compile(r"\|(?:\s*:?-+:?\s*\|)+$")
README_END = ["Develop", "License"]
# wolfpack.py reads these line by line, so their layout is data.
SKIP = "plugins/wolfpack/templates/"


def tidy(text):
    """The text in the standard layout."""
    lines = text.replace("\r\n", "\n").split("\n")
    out, start = [], 0
    if lines[0] == "---" and "---" in lines[1:]:
        start = lines.index("---", 1) + 1
        out = [line.rstrip() for line in lines[:start]]
    fence = None       # the marker that closes the open code block
    block = None       # what the current run of lines is: text, list, table, heading, code
    for line in lines[start:]:
        mark = FENCE.match(line)
        if fence:
            out.append(line)
            if mark and mark[1].startswith(fence) and not mark[2].strip():
                fence, block = None, "code"
            continue
        line = line.rstrip()
        if not line:
            if out and out[-1]:
                out.append("")
            block = None
            continue
        indented = line[0] == " "
        if mark:
            kind = "code"
        elif HEADING.match(line):
            kind = "heading"
        elif line[0] == "|":
            kind = "table"
        elif LIST.match(line) and (block != "text" or LIST_AFTER_TEXT.match(line)):
            kind = "list"
        else:
            kind = "list" if block == "list" else "text"
        # Inside a list item, a blank line would change the list, so indented lines stay as they are.
        if block and not indented and (kind != block or kind == "heading"):
            out.append("")
        if mark:
            fence = mark[1]
        elif kind == "table" and TABLE_RULE.match(line):
            line = "|" + "|".join(re.sub(r"-+", "---", cell.strip()) for cell in line[1:-1].split("|")) + "|"
        elif kind == "list":
            line = re.sub(r"^(\s*)[*+] ", r"\1- ", line)
        out.append(line)
        if not (indented and block == "list"):
            block = kind
    return "\n".join(out).strip("\n") + "\n"


def headings(text):
    """(level, title) of each heading outside code blocks."""
    fence, found = None, []
    for line in text.split("\n"):
        mark = FENCE.match(line)
        if fence:
            fence = None if mark and mark[1].startswith(fence) and not mark[2].strip() else fence
        elif mark:
            fence = mark[1]
        elif HEADING.match(line):
            level, title = line.split(" ", 1)
            found.append((len(level), title))
    return found


def faults(rel, text):
    """What a person must fix: these need words, not layout."""
    fence = None
    for number, line in enumerate(text.split("\n"), 1):
        mark = FENCE.match(line)
        if fence:
            fence = None if mark and mark[1].startswith(fence) and not mark[2].strip() else fence
        elif mark:
            fence = mark[1]
            if not mark[2].strip():
                yield f"{rel}:{number}: name the language of the code block (text if none fits)"
    if fence:
        yield f"{rel}: a code block is not closed"
    if Path(rel).name in ("README.md", "CHANGELOG.md", "CONTRIBUTING.md") and "/fixtures/" not in rel:
        titles = headings(text)
        if [level for level, _ in titles].count(1) != 1 or titles[0][0] != 1:
            yield f"{rel}: start with one level 1 heading, and use no other"
    if re.fullmatch(r"plugins/[^/]+/README\.md", rel):
        titles = [title for level, title in headings(text) if level == 2]
        if not {"Install", "Updates"} <= set(titles) or "](CHANGELOG.md)" not in text or titles[-2:] != README_END:
            yield f"{rel}: needs the sections Install, Updates with a link to CHANGELOG.md, then the plugin's own, then {' and '.join(README_END)} at the end"


def license_text(rel, text):
    """Each plugin's LICENSE is the root MIT text, plus its own third-party part."""
    mit = (REPO / "LICENSE").read_text(encoding="utf-8").split("\n---", 1)[0].strip()
    extra = text.replace("\r\n", "\n").split("\n---", 1)[1:]
    return "\n".join([mit, *("\n---" + part.rstrip() for part in extra)]) + "\n"


def main():
    check = sys.argv[1:] == ["--check"]
    if sys.argv[1:] and not check:
        sys.exit(__doc__)
    listed = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"], cwd=REPO,
                            capture_output=True, text=True, check=True).stdout.split("\0")
    found = []
    for rel in sorted(set(listed)):
        path = REPO / rel
        if not (rel.endswith(".md") or path.name == "LICENSE") or rel.startswith(SKIP) or not path.is_file():
            continue
        old = path.read_bytes().decode("utf-8")
        new = tidy(old) if rel.endswith(".md") else license_text(rel, old)
        if new != old:
            if check:
                found.append(f"{rel}: not in the standard layout, run make format")
            else:
                path.write_bytes(new.encode("utf-8"))
                print(f"fixed {rel}")
        if rel.endswith(".md"):
            found += faults(rel, new)
    sys.exit("\n".join(found) if found else 0)


if __name__ == "__main__":
    main()
