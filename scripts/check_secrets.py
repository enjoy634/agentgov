"""Block secret-bearing files and common credential patterns.

Used by pre-commit and CI. Scans tracked files plus untracked files that are not git-ignored;
findings report a path and line number without echoing the suspected value. This is a lightweight
guard, not a replacement for a full secret scanner or provider-side key rotation.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

SECRET_PATTERNS: dict[str, re.Pattern[str]] = {
    "OpenAI/DeepSeek-style API key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "GitHub fine-grained token": re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    "AWS access key id": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),
    "AgentGov API key": re.compile(r"\bag_[A-Za-z0-9_-]{20,}\b"),
    "JWT-like token": re.compile(
        r"\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\b"
    ),
    "private key block": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
}

FORBIDDEN_NAMES = {".env", "id_rsa", "id_ed25519", "secrets.json"}
FORBIDDEN_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".jks"}
ALLOWED_EXCEPTIONS = {".env.example"}


def candidate_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        check=True,
        capture_output=True,
    )
    entries = result.stdout.decode("utf-8").split("\0")
    return [Path(entry) for entry in entries if entry]


def main() -> int:
    try:
        files = candidate_files()
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"secret scan: could not list tracked files: {exc}", file=sys.stderr)
        return 2

    problems: list[str] = []
    for path in files:
        if path.name in ALLOWED_EXCEPTIONS:
            continue
        if path.name in FORBIDDEN_NAMES or path.suffix.lower() in FORBIDDEN_SUFFIXES:
            problems.append(f"{path}: secret-bearing file must not be tracked")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            for label, pattern in SECRET_PATTERNS.items():
                if pattern.search(line):
                    problems.append(f"{path}:{line_number}: possible {label}")

    if problems:
        print("Potential secrets detected (values intentionally not printed):", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        print(
            "Remove the value from history and rotate the credential at the provider.",
            file=sys.stderr,
        )
        return 1
    print(f"secret scan passed ({len(files)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
