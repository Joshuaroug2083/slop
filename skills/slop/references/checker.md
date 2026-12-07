# Checker

Run the bundled tool from a terminal or scripting tool with Python 3.11 or newer.
Find `scripts/slop.py` relative to the installed `SKILL.md`. Run it with
`--root` pointing at the project under review and `--config` pointing at a
trusted configuration. Use an absolute script path if the current directory
differs from the skill location.

```sh
python path/to/slop/scripts/slop.py check --root . --config slop.toml
python path/to/slop/scripts/slop.py check --root . --config slop.toml --json > ../attempt-1.json
python path/to/slop/scripts/slop.py compare ../attempt-2.json ../attempt-1.json
```

The check runs exactly the argument arrays selected in the config. Read and trust
the config and the tools it launches before using it. Pick check-only formatter
commands. Tests and other project tools can still create caches or artifacts.
For a static-only request, inspect source and existing evidence without launching
project code.

## Configuration

Each `[[checks]]` entry needs a unique lowercase `id`, a `kind` of
`format`, `lint`, `test`, or `security`, and a `command` argument array.
The special argument `{python}` uses the Python interpreter that started Slop.

- `required` defaults to true. A failed, missing, timed-out, or unlaunchable
  required command fails the check. Set `required = false` for advisory checks.
- `timeout` defaults to 120 seconds per command and can be set between 1 and
  3,600.
- `parser` defaults to `locations`, which looks for file and line references.
  Use `ruff`, `eslint`, `pip-audit`, or `npm-audit` with the tool's JSON output,
  or `none` to collect status alone.

Exit code 0 means the required commands passed, 1 means a required command
didn't pass, and 2 means the configuration or report could not be read or used.
Keep a failed JSON report for comparison. Reports include captured locations or
advisory identifiers where available, plus diagnostics coverage and each
command's exit status. Use the original tool to investigate detailed output.

## Compare attempts

Capture reports in the same checkout with the same configuration. Keep them
outside the Git root or in an intentionally ignored location. Compare the newest
report with one or more earlier reports. Slop hashes the Git base, staged and
unstaged patches, and untracked files. It compares that with the observed
failure signature. An unchanged snapshot plus a matching failure is stronger
evidence of repetition than a matching failure across different changes.
Ignored artifacts, external state and intermittently failing checks still need
direct investigation. Without a Git snapshot the checker can compare recorded
failures, but cannot confirm the workspace repeated.

`compare` reports observations. Use [Loop recovery](loop-recovery.md) to
decide which check can move the investigation forward. Required and advisory
repetitions are reported separately, including after the required checks recover.
