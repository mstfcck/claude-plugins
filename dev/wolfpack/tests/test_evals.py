"""Eval case files must load in `claude plugin eval`: one bad frontmatter stops every eval command (exit 2).

The standard library has no YAML parser, and `claude plugin validate` does not read eval files, so this
checks the YAML subset the cases use: `key: value` lines, where a plain (unquoted) value must not hold
": " (a YAML error) or " #" (a comment that silently cuts the value); quoted values must close.
"""
import json
import re
import unittest
from pathlib import Path

EVALS = Path(__file__).resolve().parents[3] / "plugins" / "wolfpack" / "evals"
KEY = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):(?:\s+(.*))?$")


def problems(text, frontmatter):
    if frontmatter:
        if not text.startswith("---\n") or text.count("\n---\n") < 1:
            return ["no `---` frontmatter block"]
        text = text[4:].split("\n---\n", 1)[0]
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith((" ", "\t", "#")):
            continue
        m = KEY.match(line)
        if not m:
            out.append(f"line {n}: not `key: value`: {line[:60]}")
            continue
        value = (m.group(2) or "").strip()
        if not value or value[0] in "[{":
            if value and value[-1] not in "]}":
                out.append(f"line {n}: `{m.group(1)}` flow value does not close")
            continue
        if value[0] == '"':
            try:
                json.loads(value)
            except ValueError:
                out.append(f"line {n}: `{m.group(1)}` double-quoted value does not parse")
        elif value[0] == "'":
            if not (value.endswith("'") and len(value) > 1):
                out.append(f"line {n}: `{m.group(1)}` single-quoted value does not close")
        elif value[0] in "@`%&*!|>":
            out.append(f"line {n}: `{m.group(1)}` starts with `{value[0]}`; quote it")
        elif ": " in value or value.endswith(":"):
            out.append(f"line {n}: `{m.group(1)}` holds ': ' unquoted (YAML error); quote the value")
        elif " #" in value:
            out.append(f"line {n}: `{m.group(1)}` holds ' #', which starts a YAML comment; quote the value")
    return out


def case_dirs(root):
    """Eval cases: folders with a prompt.md or case.yaml. Others (results/ from an eval run) are not cases."""
    return sorted(p for p in root.iterdir() if p.is_dir() and ((p / "prompt.md").exists() or (p / "case.yaml").exists()))


class EvalFilesTest(unittest.TestCase):
    def test_only_folders_with_case_files_are_cases(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a-case").mkdir()
            (root / "a-case" / "prompt.md").write_text("---\ndescription: x\n---\ny\n")
            (root / "results" / "run-1").mkdir(parents=True)  # what `claude plugin eval` leaves behind
            self.assertEqual([p.name for p in case_dirs(root)], ["a-case"])

    def test_prompt_frontmatter_and_case_yaml_load(self):
        cases = case_dirs(EVALS)
        self.assertTrue(cases)
        for case in cases:
            for name, frontmatter in (("prompt.md", True), ("case.yaml", False)):
                path = case / name
                if not frontmatter and not path.exists():
                    continue  # case.yaml is optional for cases without a scaffold
                self.assertTrue(path.is_file(), f"{case.name}/{name}")
                text = path.read_text(encoding="utf-8")
                if not frontmatter:
                    text = text.split("\n---\n", 1)[0]  # case.yaml may hold a second document
                self.assertEqual(problems(text, frontmatter), [], f"{case.name}/{name}")

    def test_the_checker_catches_the_errors_that_broke_eval(self):
        self.assertTrue(problems("---\ndescription: A case. Note: this breaks\n---\nx\n", True))
        self.assertTrue(problems("---\nexpected: colours #fff and #000\n---\nx\n", True))
        self.assertEqual(problems('---\ndescription: "A case. Note: fine, #fff"\ntags: [a, b]\n---\nx\n', True), [])


if __name__ == "__main__":
    unittest.main()
