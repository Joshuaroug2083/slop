#!/usr/bin/env python3
"""Run repository checks and compare observed coding attempts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
from importlib import import_module
from pathlib import Path

sys.dont_write_bytecode = True
diagnostics = import_module("diagnostics").diagnostics

CHECK_KINDS = {"format", "lint", "test", "security"}
PARSERS = {"locations", "ruff", "eslint", "pip-audit", "npm-audit", "none"}
MAX_CAPTURE = 512 * 1024
ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")


def load_checks(config_path):
    with config_path.open("rb") as stream:
        config = tomllib.load(stream)
    checks = config.get("checks")
    if set(config) != {"checks"} or not isinstance(checks, list) or not checks:
        raise ValueError("configuration needs one or more [[checks]] entries")

    checks_by_id = {}
    allowed = {"id", "kind", "command", "required", "timeout", "parser"}
    for check in checks:
        if not isinstance(check, dict) or check.keys() - allowed:
            raise ValueError("unknown field in [[checks]]")
        name = check.get("id")
        kind = check.get("kind")
        command = check.get("command")
        required = check.get("required", True)
        timeout = check.get("timeout", 120)
        parser = check.get("parser", "locations")
        if (
            not isinstance(name, str)
            or not ID_PATTERN.fullmatch(name)
            or name in checks_by_id
        ):
            raise ValueError("each check needs a unique lowercase id")
        if not isinstance(kind, str) or kind not in CHECK_KINDS:
            raise ValueError(f"{name}: unknown check kind")
        if (
            not isinstance(command, list)
            or not command
            or any(not isinstance(arg, str) or "\x00" in arg for arg in command)
            or not command[0].strip()
        ):
            raise ValueError(f"{name}: command must be a nonempty argument array")
        if (
            type(required) is not bool
            or type(timeout) is not int
            or not 1 <= timeout <= 3600
        ):
            raise ValueError(
                f"{name}: required must be a boolean and timeout must be 1–3600 seconds"
            )
        if not isinstance(parser, str) or parser not in PARSERS:
            raise ValueError(f"{name}: unknown diagnostics parser")
        checks_by_id[name] = {
            "id": name,
            "kind": kind,
            "command": command,
            "required": required,
            "timeout": timeout,
            "parser": parser,
        }
    if not any(check["required"] for check in checks_by_id.values()):
        raise ValueError("at least one check must be required")
    return checks_by_id.values()


def digest(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=True).encode()
    return hashlib.sha256(data).hexdigest()


def git_output(root, *args):
    return subprocess.run(
        ["git", "--no-optional-locks", "-C", str(root), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=True,
        timeout=30,
    ).stdout


def patch_digest(root, options):
    # Stream patches into a temporary file so large binary changes stay out of memory.
    with tempfile.TemporaryFile() as patch:
        subprocess.run(
            [
                "git",
                "--no-optional-locks",
                "-C",
                str(root),
                "diff",
                *options,
                "--binary",
                "--no-ext-diff",
                "--no-textconv",
                "--",
            ],
            stdout=patch,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=30,
        )
        patch.seek(0)
        return hashlib.file_digest(patch, "sha256").digest()


def snapshot(root):
    """Hash tracked changes and untracked files without reporting their contents."""
    try:
        git_root = Path(
            os.fsdecode(
                git_output(root, "rev-parse", "--show-toplevel").rstrip(b"\r\n")
            )
        )
        if git_root.resolve() != root:
            return None
        base = git_output(root, "rev-parse", "--verify", "HEAD").strip()
        state = hashlib.sha256(base)
        for options in ((), ("--cached",)):
            state.update(patch_digest(root, options))
        untracked = git_output(root, "ls-files", "--others", "--exclude-standard", "-z")
        for name in sorted(untracked.split(b"\x00")):
            if not name:
                continue
            state.update(hashlib.sha256(name).digest())
            file = root / os.fsdecode(name)
            if file.is_symlink():
                state.update(hashlib.sha256(os.fsencode(os.readlink(file))).digest())
            elif file.is_file() and file.resolve().is_relative_to(root):
                with file.open("rb") as stream:
                    state.update(hashlib.file_digest(stream, "sha256").digest())
            else:
                return None
        return state.hexdigest()
    except (OSError, RuntimeError, subprocess.SubprocessError):
        return None


def command_args(check, root):
    args = [sys.executable if arg == "{python}" else arg for arg in check["command"]]
    program = args[0]
    if os.path.dirname(program):
        candidate = (root / program).resolve()
        if not candidate.is_file():
            return None
        args[0] = str(candidate)
    else:
        resolved = shutil.which(program)
        if resolved is None:
            return None
        args[0] = resolved
    return args


def stop_process(process):
    if os.name == "nt":
        try:
            subprocess.run(
                [
                    str(
                        Path(os.environ.get("SystemRoot", r"C:\Windows"))
                        / "System32"
                        / "taskkill.exe"
                    ),
                    "/T",
                    "/F",
                    "/PID",
                    str(process.pid),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            pass
        if process.poll() is None:
            process.kill()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait()


def run_check(check, root):
    args = command_args(check, root)
    outcome = {key: check[key] for key in ("id", "kind", "required")}
    outcome.update(
        status="missing",
        exit_code=None,
        findings=[],
        failure_fingerprint=None,
        diagnostics="unavailable",
    )
    if args is None:
        return outcome

    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        try:
            process = subprocess.Popen(
                args,
                cwd=root,
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=stderr,
                start_new_session=os.name != "nt",
            )
        except OSError:
            outcome["status"] = "error"
            return outcome
        try:
            exit_code = process.wait(timeout=check["timeout"])
        except subprocess.TimeoutExpired:
            stop_process(process)
            outcome["status"] = "timeout"
            return outcome
        except KeyboardInterrupt:
            stop_process(process)
            raise
        stdout.seek(0)
        stderr.seek(0)
        stdout_data = stdout.read(MAX_CAPTURE + 1)
        stderr_data = stderr.read(MAX_CAPTURE + 1)

    stdout_text = stdout_data[:MAX_CAPTURE].decode("utf-8", errors="replace")
    stderr_text = stderr_data[:MAX_CAPTURE].decode("utf-8", errors="replace")
    output = f"{stdout_text}\n{stderr_text}"
    diagnostic_input = (
        output if check["parser"] in {"locations", "none"} else stdout_text
    )
    findings, diagnostics_state = diagnostics(diagnostic_input, check["parser"], root)
    outcome.update(
        status="passed" if exit_code == 0 else "failed",
        exit_code=exit_code,
        findings=findings,
        diagnostics="truncated"
        if max(len(stdout_data), len(stderr_data)) > MAX_CAPTURE
        else diagnostics_state,
    )
    if exit_code != 0:
        # Stack traces can contain checkout paths and timings. Use parsed evidence when possible.
        if findings and check["parser"] not in {"locations", "none"}:
            evidence = findings
        else:
            normalized = output.replace(str(root), "<root>").replace(
                root.as_posix(), "<root>"
            )
            normalized = re.sub(
                r"\b\d+(?:\.\d+)?\s*(?:ms|seconds?|s)\b", "<duration>", normalized
            )
            normalized = re.sub(r"(?m)^\s*(?:#\s+)?duration_ms:.*$", "", normalized)
            evidence = " ".join(normalized.split())
        outcome["failure_fingerprint"] = digest([check["id"], exit_code, evidence])
    return outcome


def run(args):
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("--root must name a directory")
    config = (root / args.config).resolve(strict=True)
    checks = list(load_checks(config))
    before = snapshot(root)
    results = []
    for check in checks:
        started = time.monotonic()
        result = run_check(check, root)
        result["duration_ms"] = round((time.monotonic() - started) * 1000)
        results.append(result)
    after = snapshot(root)
    return {
        "schema_version": 1,
        "root": str(root),
        "config_fingerprint": digest(checks),
        "snapshot_before": before,
        "snapshot": after,
        "workspace_changed_during_checks": before != after
        if before and after
        else None,
        "blocking_passed": all(
            result["status"] == "passed" for result in results if result["required"]
        ),
        "checks": results,
    }


def read_report(file):
    with file.open(encoding="utf-8-sig") as stream:
        report = json.load(stream)
    if (
        not isinstance(report, dict)
        or report.get("schema_version") != 1
        or not isinstance(report.get("root"), str)
        or not isinstance(report.get("config_fingerprint"), str)
        or not isinstance(report.get("checks"), list)
        or any(
            not isinstance(check, dict)
            or not isinstance(check.get("id"), str)
            or type(check.get("required")) is not bool
            or check.get("status")
            not in ("passed", "failed", "missing", "timeout", "error")
            or (
                check.get("failure_fingerprint") is not None
                and not isinstance(check["failure_fingerprint"], str)
            )
            for check in report["checks"]
        )
    ):
        raise ValueError("compare requires reports created by slop check")
    return report


def compare(current, previous):
    eligible = [
        report
        for report in previous
        if report["root"] == current["root"]
        and report["config_fingerprint"] == current["config_fingerprint"]
    ]
    repeated = set()
    same_snapshot = set()
    failures = {
        check["id"]: check["failure_fingerprint"]
        for check in current["checks"]
        if check["status"] == "failed" and check.get("failure_fingerprint")
    }
    for report in eligible:
        matches = {
            check["id"]
            for check in report["checks"]
            if check["status"] == "failed"
            and check["id"] in failures
            and check.get("failure_fingerprint") == failures[check["id"]]
        }
        repeated.update(matches)
        if current.get("snapshot") and current["snapshot"] == report.get("snapshot"):
            same_snapshot.update(matches)

    required = {check["id"] for check in current["checks"] if check["required"]}
    blocking = repeated & required
    advisory = repeated - required
    if not eligible:
        state = "incomparable"
    elif blocking & same_snapshot:
        state = "repeated_snapshot_and_failure"
    elif blocking:
        state = "repeated_failure"
    elif advisory:
        state = "advisory_failure_repeated"
    else:
        state = "no_matching_failure"
    return {
        "state": state,
        "required_repeated": sorted(blocking),
        "advisory_repeated": sorted(advisory),
    }


def text_report(report):
    for check in report["checks"]:
        required = "required" if check["required"] else "advisory"
        detail = (
            f", exit {check['exit_code']}" if check["exit_code"] is not None else ""
        )
        print(f"{check['id']} ({check['kind']}, {required}): {check['status']}{detail}")
        for finding in check["findings"]:
            location = finding.get("file", "")
            if finding.get("line"):
                location += f":{finding['line']}"
            if finding.get("column"):
                location += f":{finding['column']}"
            print(
                "  "
                + " ".join(
                    filter(
                        None, (location, finding.get("rule"), finding.get("package"))
                    )
                )
            )
        if check["diagnostics"] in {"truncated", "unparsed"}:
            print(f"  Diagnostic coverage: {check['diagnostics']}")
    if report["workspace_changed_during_checks"]:
        print(
            "Workspace content changed during checks. Inspect the diff before proceeding."
        )
    if report["snapshot"] is None:
        print(
            "Git snapshot unavailable. Loop comparison can still compare reported failures."
        )
    print(
        "Required checks "
        + ("passed." if report["blocking_passed"] else "did not pass.")
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    check = commands.add_parser(
        "check", help="run an explicitly selected trusted check configuration"
    )
    check.add_argument("--root", type=Path, default=Path.cwd())
    check.add_argument("--config", type=Path, required=True)
    check.add_argument(
        "--json", action="store_true", help="write the full report to stdout"
    )
    compare_parser = commands.add_parser(
        "compare", help="compare a check report with earlier attempts"
    )
    compare_parser.add_argument("current", type=Path)
    compare_parser.add_argument("previous", type=Path, nargs="+")
    compare_parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.action == "check":
            report = run(args)
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                text_report(report)
            return 0 if report["blocking_passed"] else 1

        result = compare(
            read_report(args.current), [read_report(path) for path in args.previous]
        )
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            label = result["state"].replace("_", " ").capitalize()
            print(f"{label}.")
            for key in ("required_repeated", "advisory_repeated"):
                if result[key]:
                    print(
                        f"  {key.split('_')[0].capitalize()}: " + ", ".join(result[key])
                    )
        return 0
    except KeyboardInterrupt:
        print("Slop: interrupted", file=sys.stderr)
        return 130
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Slop: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
