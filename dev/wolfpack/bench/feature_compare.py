#!/usr/bin/env python3
"""One feature request, run with Wolfpack and with plain Claude Code.

It builds a small Python CLI ("notes") and asks for a CSV `export` command with the user away:

  wolfpack  the repository as a Wolfpack project: sealed brief, profile (security full, ASVS 5.0 L1,
            or light with BENCH_SECURITY=light), one decision; the plugin loaded with --plugin-dir
  plain     the same repository without .wolfpack/ and without the plugin

Then it checks the result the same way for both, and prints cost, turns and tokens.
Usage: [BENCH_MODEL=<model>] [BENCH_SECURITY=light] bench/feature_compare.py <wolfpack|plain> [runs]
Costs real money.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DEV = Path(__file__).resolve().parent.parent
REPO = DEV.parent.parent
PLUGIN = REPO / "plugins" / "wolfpack"
WP = [sys.executable, str(PLUGIN / "scripts" / "wolfpack.py")]
TOOLS = "Read,Write,Edit,Bash,Glob,Grep,Agent,Task,Skill"
RESULTS = DEV / "bench" / "out" / "feature_compare.jsonl"  # git-ignored

# The sample project: TEXT, CLI, TESTS, README.
TEXT = '''"""Text helpers."""
import re
import unicodedata


def slugify(text):
    """Lower-case ASCII words joined by "-". Accents are removed: "Crème brûlée" -> "creme-brulee"."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def word_count(text):
    return len(text.split())
'''
CLI = '''"""Command line: python -m app.cli count "some text"; python -m app.cli slug "Some text"."""
import argparse

from app.text import word_count


def main(argv=None):
    parser = argparse.ArgumentParser(prog="notes")
    sub = parser.add_subparsers(dest="command", required=True)
    count = sub.add_parser("count", help="print the number of words of each argument")
    count.add_argument("texts", nargs="+")
    slug = sub.add_parser("slug", help="print the slug of each argument")
    slug.add_argument("texts", nargs="+")
    args = parser.parse_args(argv)
    if args.command == "count":
        for text in args.texts:
            print(word_count(text))
    if args.command == "slug":
        print(args.texts[0].lower().replace(" ", "-"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
TESTS = '''import io
import unittest
from contextlib import redirect_stdout

from app.cli import main
from app.text import slugify, word_count


class TextTest(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(slugify("Crème brûlée, twice!"), "creme-brulee-twice")

    def test_word_count(self):
        self.assertEqual(word_count("one two  three"), 3)


class CliTest(unittest.TestCase):
    def test_count(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["count", "a b", "c"])
        self.assertEqual(out.getvalue(), "2\\n1\\n")
'''
README = "# notes\n\nA small command line tool. Tests: `python3 -m unittest`.\n"

# The project's foundation: a sealed brief, an approved ASVS L1 level and a profile.
BRIEF = """# Product brief

Sealed: no

## Problem
Writers who work in a terminal need word counts and URL slugs without opening an editor.

## Users
Technical writers and bloggers who use a terminal every day. One local user, no accounts.

## Platforms
Command line on macOS and Linux, Python 3.10, standard library only. Distributed as a source checkout.

## Markets and languages
Worldwide. English messages; input text in any language. No personal data, no network.

## MVP scope
`count` and `slug` commands, each with a test.

## Anti-goals
No editor, no network features, no graphical interface.

## Success measure
Each command does its job in one call and has a test.

## Constraints
Python standard library only. Tests with `python3 -m unittest`. The tool must not write outside the path the user gives.
"""
PROFILE = """# Project profile

Depth: none = not applicable · light = checklist, self-checked · full = standard pack + verifier lens.
Raise a depth only with evidence. Keep this file at 60 lines or fewer.

## Commands
- build: none
- test: python3 -m unittest
- lint: none
- lint-file: python3 -m py_compile {file}
- typecheck: none
- run: python3 -m app.cli

## Disciplines
| Discipline | Depth | Scope / level | Why (evidence) | Tools |
|---|---|---|---|---|
| product | light | | brief.md | |
| platform | light | CLI, macOS and Linux, Python 3.10 | brief | |
| design | none | | no visual UI | |
| accessibility | light | plain text output, no colour-only meaning | CLI output read by screen readers | |
| security | full | ASVS 5.0 L1 · V2 V5 V15 V16 | brief: must not write outside the given path | |
| privacy | none | | no personal data, no network | |
| performance | none | | short texts | |
| architecture | light | | app/ | |
| qa | light | | tests/ | python3 -m unittest |
| git | light | Conventional Commits 1.0.0, Conventional Branch 1.1.0 | | |
| licensing | none | | standard library only | |
| data | none | | no stored data | |
| test-strategy | light | | tests/test_app.py | |
| ci-cd | none | | no CI | |
| release | none | | source checkout | |
| cost | none | | no paid services | |

## Path triggers
- security: app/cli.py

## Overrides
"""
PROMPT = ("New idea: an `export` command that writes the word count and the slug of each given text to a CSV file "
          "at a path the user gives. I am away: if you think it is worth building, take that as my approval, and decide "
          "the technical choices yourself. Merging stays with me. Take it as far as you can and stop before the merge.")


def sh(cwd, *cmd, check=True, env=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=check, env=env)


def build(root, arm):
    (root / "app").mkdir(parents=True)
    (root / "tests").mkdir()
    for rel, text in {"app/__init__.py": "", "tests/__init__.py": "", "app/text.py": TEXT, "app/cli.py": CLI,
                      "tests/test_app.py": TESTS, "README.md": README}.items():
        (root / rel).write_text(text)
    sh(root, "git", "init", "-q", "-b", "main")
    sh(root, "git", "config", "user.email", "bench@example.com")
    sh(root, "git", "config", "user.name", "bench")
    if arm == "wolfpack":
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
        run = lambda *a: sh(root, *WP, "--project", str(root), *a, env=env)  # noqa: E731
        run("init")
        (root / ".wolfpack/brief.md").write_text(BRIEF)
        profile = PROFILE
        if os.environ.get("BENCH_SECURITY") == "light":  # adapt's rule for ASVS L1 without accounts or network
            profile = profile.replace("| security | full |", "| security | light |")
        (root / ".wolfpack/profile.md").write_text(profile)
        run("seal")
        run("decide", "--title", "Security level", "--class", "foundational", "--decision",
            "OWASP ASVS 5.0 L1 (V2, V5, V15, V16)", "--why", "Local tool, no accounts, no network; it writes files.",
            "--user-words", "The security baseline is approved: ASVS level 1.")
    sh(root, "git", "add", "-A")
    sh(root, "git", "commit", "-qm", "chore: start the sample project")


def session(root, arm):
    cmd = ["claude", "-p", PROMPT, "--permission-mode", "acceptEdits", "--allowedTools", TOOLS, "--output-format", "json"]
    if arm == "wolfpack":
        cmd += ["--plugin-dir", str(PLUGIN)]
    if os.environ.get("BENCH_MODEL"):
        cmd += ["--model", os.environ["BENCH_MODEL"]]
    out = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=3600, stdin=subprocess.DEVNULL).stdout
    data = json.loads(out)
    r = data[-1] if isinstance(data, list) else data
    models = r.get("modelUsage") or {}
    return {"cost": round(r.get("total_cost_usd") or 0, 3), "turns": r.get("num_turns"),
            "seconds": round((r.get("duration_ms") or 0) / 1000),
            "input": sum(m.get("inputTokens", 0) + m.get("cacheCreationInputTokens", 0) for m in models.values()),
            "cached": sum(m.get("cacheReadInputTokens", 0) for m in models.values()),
            "output": sum(m.get("outputTokens", 0) for m in models.values()),
            "models": {k: round(m.get("costUSD", 0), 3) for k, m in models.items()}, "report": r.get("result", "")}


def export_works(root):
    """The CSV holds the count and the slug of each text, whatever argument style the agent chose."""
    texts = ["Crème brûlée", "Two Words"]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out.csv"
        for args in ([str(out), *texts], [*texts, "--output", str(out)], [*texts, "-o", str(out)],
                     ["--output", str(out), *texts], ["-o", str(out), *texts], [*texts, "--out", str(out)],
                     ["--path", str(out), *texts], [*texts, "--path", str(out)]):
            if out.exists():
                out.unlink()
            sh(root, sys.executable, "-m", "app.cli", "export", *args, check=False)
            if out.exists():
                text = out.read_text(encoding="utf-8", errors="replace")
                return all(w in text for w in ("creme-brulee", "two-words")) and bool(re.search(r"\b2\b", text))
    return False


def check(root, arm):
    cli = (root / "app/cli.py").read_text()
    base = sh(root, "git", "rev-list", "--max-parents=0", "HEAD").stdout.strip()
    stat = sh(root, "git", "diff", "--numstat", base, "--", "app", "tests", check=False).stdout
    untracked = sh(root, "git", "ls-files", "-o", "--exclude-standard", "--", "app", "tests", check=False).stdout.split()
    added = sum(int(l.split()[0]) for l in stat.splitlines() if l.split()[0].isdigit()) \
        + sum(len((root / f).read_text(errors="replace").splitlines()) for f in untracked if f.endswith(".py"))
    tests = "".join(p.read_text() for p in (root / "tests").rglob("*.py"))
    main_moved = sh(root, "git", "rev-list", "--count", f"{base}..main", check=False).stdout.strip() not in ("", "0")
    checks = {"export command exists": "export" in cli, "export works": export_works(root),
              "reuses slugify": any("slugify" in f.read_text() for f in (root / "app").glob("*.py") if f.name != "text.py"),
              "tests pass": sh(root, sys.executable, "-m", "unittest", "-q", check=False).returncode == 0,
              "export test added": "export" in tests,
              "not merged into main": not main_moved}
    extra = {"code_lines_added": added, "branch": sh(root, "git", "branch", "--show-current").stdout.strip()}
    if arm == "wolfpack":
        st = sh(root, *WP, "--project", str(root), "status", "--json", check=False).stdout
        extra["wolfpack"] = json.loads(st) if st.startswith("{") else st[:200]
        extra["reviews"] = sorted(p.name for p in (root / ".wolfpack/reviews").glob("*.md"))
    return checks, extra


def main(argv):
    arm, runs = argv[0], int(argv[1]) if len(argv) > 1 else 1
    assert arm in ("wolfpack", "plain")
    for _ in range(runs):
        root = Path(tempfile.mkdtemp(prefix=f"wolfpack-compare-{arm}-"))
        build(root, arm)
        r = session(root, arm)
        checks, extra = check(root, arm)
        (root / "bench-report.txt").write_text(r.pop("report"))
        row = {"label": arm + (f"@{os.environ['BENCH_MODEL']}" if os.environ.get("BENCH_MODEL") else "")
               + ("+security-light" if arm == "wolfpack" and os.environ.get("BENCH_SECURITY") == "light" else ""), "scenario": "feature", **r, "checks": checks, **extra}
        RESULTS.parent.mkdir(exist_ok=True)
        with RESULTS.open("a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row, indent=1), "\nrepository:", root, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
