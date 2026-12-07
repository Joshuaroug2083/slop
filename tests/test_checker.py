"""Run Slop as a user would, from fresh project-scoped installations."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills" / "slop"
SCRIPT = SKILL / "scripts" / "slop.py"


def entry(name, command, *, kind="test", required=True, parser="locations", timeout=10):
    return (
        f'[[checks]]\nid = "{name}"\nkind = "{kind}"\n'
        f"command = {json.dumps(command)}\n"
        f"required = {str(required).lower()}\n"
        f'parser = "{parser}"\ntimeout = {timeout}\n'
    )


class CheckerTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory(prefix="slop-test-")
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.root = self.scratch / "project with spaces"
        self.root.mkdir()
        self.config = self.root / "slop.toml"

    def cli(self, *args, script=SCRIPT):
        return subprocess.run(
            [sys.executable, str(script), *map(str, args)],
            cwd=self.scratch,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )

    def check(self, script=SCRIPT):
        result = self.cli(
            "check",
            "--root",
            self.root,
            "--config",
            self.config.name,
            "--json",
            script=script,
        )
        self.assertIn(result.returncode, (0, 1), result.stderr)
        return result.returncode, json.loads(result.stdout)

    def git(self, *args):
        subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            check=True,
            timeout=20,
        )

    def write(self, name, content):
        (self.root / name).write_text(content, encoding="utf-8")

    def save_report(self, name, report):
        path = self.scratch / name
        path.write_text(json.dumps(report), encoding="utf-8")
        return path

    def test_checker_runs_from_installed_skill_in_every_layout(self):
        self.write("verify.py", "assert 2 + 2 == 4\n")
        self.config.write_text(
            entry("tests", ["{python}", "verify.py"]), encoding="utf-8"
        )
        for layout in (".agents", ".claude", ".github", ".opencode"):
            with self.subTest(layout=layout):
                installed = self.root / layout / "skills" / "slop"
                shutil.copytree(
                    SKILL, installed, ignore=shutil.ignore_patterns("__pycache__")
                )
                self.assertTrue((installed / "SKILL.md").is_file())
                self.assertTrue((installed / "references" / "checker.md").is_file())
                self.assertTrue(
                    (installed / "references" / "security-review.md").is_file()
                )
                status, report = self.check(installed / "scripts" / "slop.py")
                self.assertEqual(status, 0)
                self.assertEqual(report["checks"][0]["status"], "passed")
                self.assertEqual(report["root"], str(self.root.resolve()))
                self.assertFalse((installed / "scripts" / "__pycache__").exists())

    def test_required_failures_missing_tools_and_timeout_block(self):
        self.config.write_text(
            entry("tests", ["{python}", "-c", "raise SystemExit(7)"])
            + entry("missing", ["slop-test-command-that-does-not-exist"])
            + entry(
                "slow", ["{python}", "-c", "import time; time.sleep(20)"], timeout=1
            ),
            encoding="utf-8",
        )
        code, report = self.check()
        self.assertEqual(code, 1)
        self.assertFalse(report["blocking_passed"])
        self.assertEqual(
            [(check["status"], check["exit_code"]) for check in report["checks"]],
            [("failed", 7), ("missing", None), ("timeout", None)],
        )

    def test_advisory_failures_keep_status_and_diagnostic_location_without_raw_logs(
        self,
    ):
        self.write(
            "check.py",
            "import sys\nfrom pathlib import Path\n"
            "print(f\"{Path.cwd() / 'app.py'}:7:3: diagnostic sample\")\n"
            'print("fixture marker that should stay in raw output")\nsys.exit(1)\n',
        )
        self.write("app.py", "value = 1\n")
        self.config.write_text(
            entry("tests", ["{python}", "-c", "pass"])
            + entry("lint", ["{python}", "check.py"], kind="lint", required=False),
            encoding="utf-8",
        )
        code, report = self.check()
        self.assertEqual(code, 0)
        advisory = report["checks"][1]
        self.assertEqual(advisory["status"], "failed")
        self.assertEqual(
            advisory["findings"], [{"file": "app.py", "line": 7, "column": 3}]
        )
        self.assertNotIn("fixture marker", json.dumps(report))

    def test_supported_tool_output_is_parsed(self):
        self.write("app.py", "value = 1\n")
        fixtures = {
            "ruff": [
                {
                    "filename": "app.py",
                    "location": {"row": 2, "column": 1},
                    "code": "F401",
                }
            ],
            "eslint": [
                {
                    "filePath": "app.py",
                    "messages": [{"line": 2, "column": 1, "ruleId": "no-unused-vars"}],
                }
            ],
            "pip-audit": {
                "dependencies": [{"name": "sample", "vulns": [{"id": "EXAMPLE-1"}]}]
            },
            "npm-audit": {"vulnerabilities": {"@scope/sample": {"severity": "high"}}},
        }
        checks = []
        for parser, data in fixtures.items():
            self.write(parser + ".json", json.dumps(data))
            script = (
                "import sys; from pathlib import Path; "
                f"print(Path({(parser + '.json')!r}).read_text()); "
                "print('Advisory tool status goes to stderr', file=sys.stderr)"
            )
            checks.append(entry(parser, ["{python}", "-c", script], parser=parser))
        self.config.write_text("".join(checks), encoding="utf-8")
        code, report = self.check()
        self.assertEqual(code, 0)
        self.assertEqual(
            [result["findings"] for result in report["checks"]],
            [
                [{"file": "app.py", "line": 2, "column": 1, "rule": "F401"}],
                [{"file": "app.py", "line": 2, "column": 1, "rule": "no-unused-vars"}],
                [{"package": "sample", "rule": "EXAMPLE-1"}],
                [{"package": "@scope/sample", "rule": "high"}],
            ],
        )

    def test_invalid_config_fails_before_any_command_runs(self):
        command = ["{python}", "-c", "from pathlib import Path; Path('proof').touch()"]
        self.config.write_text(
            entry("same", command) + entry("same", command), encoding="utf-8"
        )
        result = self.cli("check", "--root", self.root, "--config", self.config.name)
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.root / "proof").exists())

    @unittest.skipUnless(
        shutil.which("git"), "Git is required for snapshot verification"
    )
    def test_loop_comparison_recognizes_repeated_state_and_progress(self):
        self.write("value.txt", "wrong\n")
        self.write(
            "verify.py",
            "import sys\nfrom pathlib import Path\n"
            "if Path('value.txt').read_text().strip() != 'right':\n"
            "    print('expected right'); sys.exit(1)\n",
        )
        self.config.write_text(
            entry("tests", ["{python}", "verify.py"]), encoding="utf-8"
        )
        self.git("init", "-b", "main")
        self.git("add", ".")
        self.git(
            "-c",
            "user.name=Slop Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-m",
            "baseline",
        )
        _, first = self.check()
        _, second = self.check()
        self.assertIsNotNone(first["snapshot"])
        self.assertEqual(first["snapshot"], second["snapshot"])
        first_report = self.save_report("first.json", first)

        self.write("note.txt", "untracked diagnostic notes\n")
        _, changed = self.check()
        self.assertNotEqual(first["snapshot"], changed["snapshot"])

        self.write("value.txt", "right\n")
        code, resolved = self.check()
        self.assertEqual(code, 0)

        for report, expected in (
            (second, "repeated_snapshot_and_failure"),
            (changed, "repeated_failure"),
            (resolved, "no_matching_failure"),
        ):
            with self.subTest(expected=expected):
                current = self.save_report("current.json", report)
                result = self.cli("compare", current, first_report, "--json")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["state"], expected)

    def test_advisory_repetition_does_not_masquerade_as_a_required_loop(self):
        self.config.write_text(
            entry("tests", ["{python}", "-c", "pass"])
            + entry(
                "advisory", ["{python}", "-c", "raise SystemExit(4)"], required=False
            ),
            encoding="utf-8",
        )
        exit_code, report = self.check()
        self.assertEqual(exit_code, 0)
        previous = self.save_report("previous.json", report)
        result = self.cli("compare", previous, previous, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout),
            {
                "state": "advisory_failure_repeated",
                "required_repeated": [],
                "advisory_repeated": ["advisory"],
            },
        )

    def test_invalid_report_is_rejected(self):
        invalid = self.save_report("invalid.json", {"schema_version": 1})
        result = self.cli("compare", invalid, invalid)
        self.assertEqual(result.returncode, 2)
        self.assertIn("reports created by slop check", result.stderr)


if __name__ == "__main__":
    unittest.main()
