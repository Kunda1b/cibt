#!/usr/bin/env python3
"""
Zero-config Conventional Commit changelog generator.

Reads git log, parses Conventional Commits, and writes CHANGELOG.md.
Works with zero configuration — defaults to parsing all conventional commits
in the current git repository.

Usage:
    python -m changeloggen                # writes CHANGELOG.md in repo root
    python -m changeloggen --output changelog/custom.md
    python -m changeloggen --tag-from v1.2.3 --tag-to v2.0.0
"""

import re
import subprocess
from collections import defaultdict
from datetime import datetime


# Mapping of conventional commit types to human-readable section names
SECTION_MAP = {
    "feat": "Features",
    "fix": "Bug Fixes",
    "docs": "Documentation",
    "style": "Styles",
    "refactor": "Refactoring",
    "perf": "Performance",
    "test": "Tests",
    "chore": "Other Changes",
    "ci": "CI / Automation",
    "build": "Build",
    "revert": "Reverts",
}

# Emoji icons for each type
TYPE_EMOJI = {
    "feat": "📌",
    "fix": "🐛",
    "docs": "📚",
    "style": "💄",
    "refactor": "🔨",
    "perf": "🚀",
    "test": "🧪",
    "chore": "⚙️",
    "ci": "🤖",
    "build": "⬜",
    "revert": "↩️",
}

# Display order for known sections (top first)
SECTION_ORDER = [
    "Features",
    "Bug Fixes",
    "Performance",
    "Documentation",
    "Tests",
    "Other Changes",
    "Styles",
    "Refactoring",
    "CI / Automation",
    "Build",
    "Reverts",
]


def _run_git(args, **kwargs):
    """Run a git command and return stdout. Returns empty string on error."""
    try:
        result = subprocess.run(
            ["git"] + args, capture_output=True, text=True, **kwargs
        )
        if result.returncode != 0:
            return ""
        return result.stdout
    except Exception:
        return ""


def _detect_repo_root():
    """Detect the root of the current git repository."""
    root = _run_git(["rev-parse", "--show-toplevel"])
    return root.strip() if root else "."


def get_current_version():
    """Determine the current version from the latest tag, or 'unreleased'."""
    try:
        out = _run_git(["describe", "--tags", "--always"])
        if not out:
            return "unreleased"
        out = out.strip()
        version = out.lstrip("v").lstrip("V")
        # If the result looks like a hash fallback, return unreleased
        if len(version) > 10 and all(c in "0123456789abcdef" for c in version[:10]):
            return "unreleased"
        return version
    except Exception:
        return "unreleased"


def get_latest_commit_date():
    """Return the date of the most recent commit as ISO string."""
    out = _run_git(["log", "-1", "--format=%ci"])
    if out.strip():
        return out.strip().split()[0]
    return datetime.now().strftime("%Y-%m-%d")


def get_commits(tag_from=None, tag_to=None):
    """
    Get full commit message bodies from git log.

    If tag_from is provided, commits after that tag are included.
    If tag_to is provided, only commits up to that tag are included.
    """
    args = ["log", "--no-merges", "--format=%B"]

    if tag_from:
        end = tag_to if tag_to else "HEAD"
        args.insert(0, f"{tag_from}..{end}")
    elif tag_to:
        args.insert(0, f"..{tag_to}")

    raw = _run_git(args)
    if not raw:
        return []
    messages = []
    for msg in raw.split("\n\n"):
        msg = msg.strip()
        if msg:
            messages.append(msg)
    return messages


def parse_conventional_commit(message):
    """
    Parse a conventional commit message.

    Format: type[(scope)]: description [body...]

    Returns (type, scope, description) where type/scope may be None for
    non-conventional commits.
    """
    stripped = message.strip()
    m = re.match(
        r"^([a-zA-Z]+)(\(([^)]*)\))?:\s+(.+)",
        stripped,
    )
    if not m:
        return None, None, stripped
    typ = m.group(1).lower()
    scope = m.group(3).strip() if m.group(3) else ""
    description = m.group(4).strip()
    return typ, scope, description


def classify_commits(commit_messages):
    """
    Given commit messages, return (grouped, other).

    grouped: dict[type] -> list[(scope, description)]
    other: list of non-conventional messages
    """
    grouped = defaultdict(list)
    other = []

    for msg in commit_messages:
        typ, scope, desc = parse_conventional_commit(msg)
        if typ is None:
            other.append(msg)
            continue
        grouped[typ].append((scope, desc))

    return dict(grouped), other


def _section_name(typ):
    return SECTION_MAP.get(typ, typ.title())


def generate_changelog_markdown(version=None, date=None, grouped=None, other=None):
    """
    Generate markdown for CHANGELOG.md.

    Parameters
    ----------
    version : str
        Version string, e.g. "1.2.3" or "unreleased".
    date : str
        Date string, e.g. "2024-01-15".
    grouped : dict[type] -> list[(scope, description)]
    other : list[str] of non-conventional commits
    """
    if version is None:
        version = get_current_version()
    if date is None:
        date = get_latest_commit_date()

    lines = []
    lines.append("# Changelog")
    lines.append("")
    lines.append(
        "All notable changes to this project will be documented in this file."
    )
    lines.append("")

    header_label = version if version != "unreleased" else "Unreleased"
    lines.append(f"## [{header_label}] - {date}")
    lines.append("")

    # Order types: known sections first, then remainder alphabetically
    all_types = list(grouped.keys()) if grouped else []
    ordered_types = []
    for section_name in SECTION_ORDER:
        # Find the first type whose section name matches
        for typ in all_types:
            if typ not in ordered_types and _section_name(typ) == section_name:
                ordered_types.append(typ)
    for typ in sorted(all_types):
        if typ not in ordered_types:
            ordered_types.append(typ)

    for typ in ordered_types:
        entries = grouped.get(typ, [])
        if not entries:
            continue
        section = _section_name(typ)
        emoji = TYPE_EMOJI.get(typ, "")
        lines.append(f"### {section}")
        for scope, desc in entries:
            emoji_str = f"{emoji} " if emoji else ""
            if scope:
                lines.append(f"- {emoji_str}({scope}): {desc}")
            else:
                lines.append(f"- {emoji_str}{desc}")
        lines.append("")

    # Non-conventional commits
    if other:
        lines.append("### Other")
        for msg in other:
            lines.append(f"- {msg}")
        lines.append("")

    lines.append("---\n")
    return "\n".join(lines)


def generate_from_repo(tag_from=None, tag_to=None, output_path="CHANGELOG.md"):
    """
    Main entry point: read repo, parse commits, generate markdown, write file.

    Parameters
    ----------
    tag_from : str or None
        Lower bound tag (exclusive). Commits after this tag are included.
    tag_to : str or None
        Upper bound tag (exclusive). Commits up to this tag are included.
    output_path : str
        Path to write CHANGELOG.md to. Relative to repo root.
    """
    root = _detect_repo_root()
    if not root:
        print("Error: not inside a git repository.")
        return False

    commits = get_commits(tag_from=tag_from, tag_to=tag_to)
    if not commits:
        print("No commit messages found. Nothing to generate.")
        return True

    grouped, other = classify_commits(commits)
    version = get_current_version()
    date = get_latest_commit_date()

    md = generate_changelog_markdown(
        version=version, date=date, grouped=grouped, other=other
    )

    full_path = output_path if output_path.startswith("/") else f"{root}/{output_path}"
    try:
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"CHANGELOG.md generated at {full_path}")
        return True
    except Exception as e:
        print(f"Error writing CHANGELOG.md: {e}")
        return False


if __name__ == "__main__":
    import sys

    output = "CHANGELOG.md"
    tag_from = None
    tag_to = None

    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--output" and i + 1 < len(args):
            output = args[i + 1]
            i += 2
        elif args[i] == "--tag-from" and i + 1 < len(args):
            tag_from = args[i + 1]
            i += 2
        elif args[i] == "--tag-to" and i + 1 < len(args):
            tag_to = args[i + 1]
            i += 2
        else:
            i += 1

    success = generate_from_repo(
        tag_from=tag_from,
        tag_to=tag_to,
        output_path=output,
    )
    sys.exit(0 if success else 1)
