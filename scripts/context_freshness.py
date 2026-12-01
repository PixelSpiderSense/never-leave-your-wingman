"""Report whether a project's AGENTS.md is still fresh against the files it cites.

An AGENTS.md written to `12-Templates/project-context.md` ends with a `## Sources` block:

    - `relative/path/to/file` | <first 12 characters of its SHA-256>

This recomputes each hash. A changed or missing source marks the context file STALE until
someone re-checks its facts and re-stamps it.

Usage:
    python context_freshness.py "<projects>/SomeProject"        # one project (or its AGENTS.md)
    python context_freshness.py "<projects>"                    # every project folder under it
    python context_freshness.py --stamp "<project>"             # rewrite the hashes after a re-check;
                                                                # one project only, never a workspace

Tests: python -m unittest discover -s scripts/tests

Exit codes: 0 = all fresh, 1 = at least one stale, 2 = a target has no usable Sources block.
"""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path

SOURCE_LINE = re.compile(r"^- `(?P<path>[^`]+)` \| (?P<hash>\S*)\s*$")


def short_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def read_sources(context_file: Path) -> list[tuple[str, str]]:
    """Return (relative path, recorded hash) for each line of the Sources block."""
    sources, in_block = [], False
    for line in context_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            in_block = line.strip() == "## Sources"
            continue
        match = SOURCE_LINE.match(line) if in_block else None
        if match:
            sources.append((match["path"], match["hash"]))
    return sources


def source_path(context_file: Path, relative: str) -> Path | None:
    """The cited file, or None when the path leads outside the project folder."""
    root = context_file.parent.resolve()
    path = (root / relative).resolve()
    return path if path.is_relative_to(root) else None


def check(context_file: Path) -> tuple[str, list[str]]:
    """Return (FRESH | STALE | NO SOURCES, the problems found)."""
    sources = read_sources(context_file)
    if not sources:
        return "NO SOURCES", []
    problems = []
    for relative, recorded in sources:
        source = source_path(context_file, relative)
        if source is None:
            problems.append(f"outside project: {relative}")
        elif not source.is_file():
            problems.append(f"missing: {relative}")
        elif short_hash(source) != recorded:
            problems.append(f"changed: {relative}")
    return ("STALE" if problems else "FRESH"), problems


def stamp(context_file: Path) -> list[str]:
    """Rewrite every hash in the Sources block from the files as they are now.

    Returns the sources that could not be hashed. If there are any, nothing is written.
    Line endings and every other line are kept exactly as they were.
    """
    lines, problems, in_block = [], [], False
    with context_file.open(encoding="utf-8", newline="") as handle:
        text = handle.read()
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        if body.startswith("## "):
            in_block = body.strip() == "## Sources"
        match = SOURCE_LINE.match(body) if in_block else None
        if match:
            source = source_path(context_file, match["path"])
            if source is None or not source.is_file():
                problems.append(f"cannot stamp: {match['path']}")
            else:
                line = f"- `{match['path']}` | {short_hash(source)}" + line[len(body):]
        lines.append(line)
    if not problems and "".join(lines) != text:
        with context_file.open("w", encoding="utf-8", newline="") as handle:
            handle.write("".join(lines))
    return problems


def stamp_target(paths: list[str]) -> Path | None:
    """The one AGENTS.md that --stamp may rewrite, or None. A workspace folder is refused."""
    if len(paths) != 1:
        return None
    path = Path(paths[0])
    if path.is_file():
        return path
    return path / "AGENTS.md" if (path / "AGENTS.md").is_file() else None


def resolve_targets(paths: list[str]) -> list[Path]:
    """A file is used as given; a project folder means its AGENTS.md; a workspace means each child's."""
    targets = []
    for raw in paths:
        path = Path(raw)
        if path.is_file():
            targets.append(path)
        elif (path / "AGENTS.md").is_file() and read_sources(path / "AGENTS.md"):
            targets.append(path / "AGENTS.md")
        elif path.is_dir():
            children = sorted(child / "AGENTS.md" for child in path.iterdir()
                              if child.is_dir() and (child / "AGENTS.md").is_file())
            # No child projects: this is a single project whose AGENTS.md has no Sources yet.
            targets.extend(children or [p for p in [path / "AGENTS.md"] if p.is_file()])
    return targets


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--stamp", action="store_true", help="rewrite hashes after re-checking the facts")
    args = parser.parse_args()
    if args.stamp:
        target = stamp_target(args.paths)
        if target is None:
            parser.error("--stamp takes exactly one project folder or AGENTS.md file, not a workspace")
        targets = [target]
    else:
        targets = resolve_targets(args.paths)
    if not targets:
        parser.error("no AGENTS.md found at the given path(s)")
    worst = 0
    for target in targets:
        if args.stamp:
            for problem in stamp(target):
                print(f"           {problem} (nothing written)")
        status, problems = check(target)
        print(f"{status:10} {target.parent.name}")
        for problem in problems:
            print(f"           {problem}")
        worst = max(worst, {"FRESH": 0, "STALE": 1, "NO SOURCES": 2}[status])
    return worst


if __name__ == "__main__":
    raise SystemExit(main())
