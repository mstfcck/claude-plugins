"""The plugin passes its own checker. Python 3.11+, stdlib only."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[3] / "plugins" / "simplified-technical-english"
CHECKER = PLUGIN / "skills" / "simplified-technical-english" / "scripts" / "ste_verifier.py"


def checker(*args, text=None):
    run = subprocess.run([sys.executable, str(CHECKER), *args], input=text, capture_output=True, text=True)
    return run.returncode, json.loads(run.stdout)


class CheckerTest(unittest.TestCase):
    def test_the_plugin_folder_is_valid(self):
        code, result = checker("--validate-plugin", str(PLUGIN))
        self.assertEqual((code, result["errors"], result["warnings"]), (0, [], []))

    def test_a_clean_procedure_passes_and_an_unapproved_word_fails(self):
        self.assertEqual(checker("--stdin", text="Remove the cover.\n")[0], 0)
        self.assertEqual(checker("--stdin", text="Utilize the tool prior to the test.\n")[0], 1)


if __name__ == "__main__":
    unittest.main()
