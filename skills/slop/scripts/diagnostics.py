"""Extract limited, stable evidence from supported checker output."""

import json
import re
from pathlib import Path, PurePosixPath, PureWindowsPath

IDENTIFIER = re.compile(r"[A-Za-z0-9@_.:/-]{1,100}")
LOCATION = re.compile(
    r"(?m)^(?:\s*File \"([^\r\n\"]+)\", line (\d+)|\s*([^\r\n:]+(?:[:]?[\\/][^\r\n:]*)?):(\d+)(?::(\d+))?(?=[:\s]|$))"
)
MAX_FINDINGS = 50


def clean_location(root, value):
    if not isinstance(value, str) or not value or any(ord(char) < 32 for char in value):
        return None
    if PureWindowsPath(value).is_absolute() and not Path(value).is_absolute():
        return None
    candidate = Path(value.removeprefix("-->").strip())
    try:
        relative = (root / candidate).resolve().relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return None
    if relative == Path(".") or any(part.startswith("<") for part in relative.parts):
        return None
    return PurePosixPath(*relative.parts).as_posix()


def value_id(value):
    return value if isinstance(value, str) and IDENTIFIER.fullmatch(value) else None


def location(root, path, line=None, column=None, rule=None):
    file = clean_location(root, path)
    if file is None:
        return None
    finding = {"file": file}
    for key, value in (("line", line), ("column", column)):
        if type(value) is int and 0 < value <= 10_000_000:
            finding[key] = value
    if value_id(rule):
        finding["rule"] = rule
    return finding


def evidence_from_json(payload, parser, root):
    if parser == "ruff" and isinstance(payload, list):
        return [
            location(
                root,
                issue.get("filename"),
                issue.get("location", {}).get("row"),
                issue.get("location", {}).get("column"),
                issue.get("code"),
            )
            for issue in payload
        ]
    if parser == "eslint" and isinstance(payload, list):
        return [
            location(
                root,
                file.get("filePath"),
                message.get("line"),
                message.get("column"),
                message.get("ruleId"),
            )
            for file in payload
            for message in file.get("messages", [])
        ]
    if (
        parser == "pip-audit"
        and isinstance(payload, dict)
        and isinstance(payload.get("dependencies"), list)
    ):
        return [
            {"package": package, "rule": rule}
            for dependency in payload["dependencies"]
            if (package := value_id(dependency.get("name")))
            for vulnerability in dependency.get("vulns", [])
            if (rule := value_id(vulnerability.get("id")))
        ]
    if (
        parser == "npm-audit"
        and isinstance(payload, dict)
        and isinstance(payload.get("vulnerabilities"), dict)
    ):
        return [
            {"package": package, "rule": severity}
            for key, issue in payload["vulnerabilities"].items()
            if (package := value_id(key))
            and (severity := value_id(issue.get("severity")))
        ]
    raise ValueError("unrecognized analyzer output")


def diagnostics(output, parser, root):
    if parser == "none":
        return [], "not_requested"
    if parser == "locations":
        findings = (
            location(
                root,
                trace_path or plain_path,
                int(trace_line or plain_line),
                int(column) if column else None,
            )
            for trace_path, trace_line, plain_path, plain_line, column in LOCATION.findall(
                output
            )
        )
    else:
        try:
            findings = evidence_from_json(json.loads(output), parser, root)
        except (AttributeError, TypeError, ValueError):
            return [], "unparsed"

    unique = {}
    for finding in findings:
        if finding:
            unique[tuple(sorted(finding.items()))] = finding
    ordered = [unique[key] for key in sorted(unique)]
    return ordered[:MAX_FINDINGS], "truncated" if len(
        ordered
    ) > MAX_FINDINGS else "parsed"
