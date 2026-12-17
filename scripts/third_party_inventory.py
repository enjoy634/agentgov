"""Generate a manual-review inventory of the installed runtime dependencies.

This is an engineering aid, not a legal opinion. License values are read from
installed distribution metadata; they are not reconciled with every package's
license files or with the terms of upstream services.
"""

from __future__ import annotations

import argparse
import tomllib
from collections.abc import Iterable
from datetime import date
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]


def _dependency_closure(roots: Iterable[str]) -> dict[str, metadata.Distribution]:
    seen: dict[str, metadata.Distribution] = {}
    stack = [Requirement(root) for root in roots]
    while stack:
        requirement = stack.pop()
        if requirement.marker is not None and not requirement.marker.evaluate({"extra": ""}):
            continue
        name = canonicalize_name(requirement.name)
        if name in seen:
            continue
        try:
            distribution = metadata.distribution(requirement.name)
        except metadata.PackageNotFoundError:
            continue
        seen[name] = distribution
        for raw in distribution.requires or ():
            try:
                child = Requirement(raw)
            except Exception:
                continue
            if child.marker is not None and not child.marker.evaluate({"extra": ""}):
                continue
            stack.append(child)
    return seen


def _declared_license(distribution: metadata.Distribution) -> tuple[str, str]:
    meta = distribution.metadata
    expression = (meta.get("License-Expression") or "").strip()
    if expression:
        return expression, "expression"
    raw = (meta.get("License") or "").strip()
    if raw:
        line = next((item.strip() for item in raw.splitlines() if item.strip()), "")
        if line and len(line) <= 160:
            return line, "metadata"
    classifiers = [
        item.rsplit("::", 1)[-1].strip()
        for item in (meta.get_all("Classifier") or [])
        if item.startswith("License ::")
    ]
    if classifiers:
        return "; ".join(dict.fromkeys(classifiers)), "classifier"
    return "NOASSERTION", "none"


def _flags(declared: str) -> list[str]:
    lower = declared.lower()
    flags = []
    if declared == "NOASSERTION":
        flags.append("no license metadata")
    if "licenseref" in lower:
        flags.append("custom/proprietary license reference")
    for token in ("lgpl", "agpl", "gpl-2", "gpl-3", "mpl-", "gplv"):
        if token in lower:
            flags.append("copyleft/weak-copyleft terms")
            break
    if " and " in lower or " or " in lower or "dual" in lower:
        flags.append("compound/choice of license")
    return flags


def render() -> str:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    core_roots = list(config["dependencies"])
    agent_roots = list(config["optional-dependencies"]["agent"])
    core = _dependency_closure(core_roots)
    agent = _dependency_closure(agent_roots)
    all_deps = {**core, **agent}
    core_direct = {canonicalize_name(Requirement(item).name) for item in core_roots}
    agent_direct = {canonicalize_name(Requirement(item).name) for item in agent_roots}

    lines = [
        "# Third-party runtime inventory (manual-review aid)",
        "",
        f"Generated {date.today().isoformat()} from installed distribution metadata in the project",
        "environment. It covers the dependency closure of `project.dependencies` and",
        "`project.optional-dependencies.agent`; it excludes the dev dependency group.",
        "",
        "**This is not a legal opinion or a verified attribution file.** The license column is",
        "what the package metadata declares (License-Expression, then License, then License",
        "classifiers). It is not reconciled with each package's license files, notices, or",
        "source repository. `NOASSERTION` and flagged entries need human review. Reproduce with:",
        "",
        "```powershell",
        "uv run --no-sync python scripts/third_party_inventory.py "
        "--output docs/legal-review-inventory.md",
        "```",
        "",
        f"- Core runtime closure: **{len(core)}** packages.",
        f"- Optional `agent` extra closure: **{len(agent)}** packages.",
        f"- Union: **{len(all_deps)}** packages.",
        "",
        "| Package | Version | Scope | Declared license (metadata) | Review flags |",
        "|---|---|---|---|---|",
    ]
    flagged: list[tuple[str, str, str]] = []
    for name in sorted(all_deps):
        distribution = all_deps[name]
        if name in agent_direct:
            scope = "direct agent extra"
        elif name in core_direct:
            scope = "direct core runtime"
        elif name in agent:
            scope = "transitive (agent extra)"
        else:
            scope = "transitive (core runtime)"
        declared, _source = _declared_license(distribution)
        flags = _flags(declared)
        flags_text = ", ".join(flags) or "—"
        lines.append(f"| `{name}` | {distribution.version} | {scope} | {declared} | {flags_text} |")
        if flags:
            flagged.append((name, distribution.version, "; ".join(flags)))
    lines += [
        "",
        "## Entries requiring particular attention",
        "",
        "These are flags, not conclusions that a license is incompatible with your use. Review the",
        "actual package source, license files, and the way it is used or distributed.",
        "",
    ]
    for name, version, flags in flagged:
        lines.append(f"- `{name}` {version}: {flags}.")
    lines += [
        "",
        "Notes:",
        "",
        "- The four `openhands-*` packages are published from the OpenHands software-agent-sdk",
        "  repository. Their installed 1.69.0 metadata does not declare a license field; the",
        "  project's THIRD_PARTY_NOTICES records the upstream MIT license, which should be",
        "  confirmed against the source at the pinned version before redistribution.",
        "- Some packages listed in the closure may be optional at runtime depending on which",
        "  model providers, tools, or extras are actually used. The inventory is deliberately",
        "  broader than a minimal code path rather than a list of proven-used packages.",
        "- License metadata can be incomplete or ambiguous. This file must not be represented as",
        "  a completed legal review or used as the sole basis for redistribution decisions.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write the Markdown inventory to this path")
    args = parser.parse_args()
    content = render()
    if args.output:
        args.output.write_text(content, encoding="utf-8")
        print(f"wrote {args.output} ({len(content)} chars)")
    else:
        print(content)


if __name__ == "__main__":
    main()
