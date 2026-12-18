#!/usr/bin/env python3
# backlog — print the DOME stack's open work, ranked items first
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-06
# Updated: 2026-12-18
# Open Source Under MIT license
"""Print every open feature in the DOME stack, the ranked ten first.

Run from the dome2 checkout, normally as `make backlog`:

    python3 -m dome2.backlog --registry stack/packages.yaml --src .. \
        --rank stack/backlog-rank.md

It only reads. Nothing it prints is stored, so the list cannot go stale.

- **Open features** are the files in each registered package's
  `process/03-features/notdone/` (`FNN-*.md`). A feature's ID is
  `<package>/<FNN>`. Its title is its first heading that starts with that
  number.
- **The ranking** is the rank file, kept by hand: one `### <ID>` block per
  feature with `- Kind:`, `- What:`, `- Why:` and `- Now:` lines. The order
  of the blocks is the priority. It holds at most `RANK_LIMIT` features.
- **Issues are not read.** They are technical debt, and each package tracks
  its own in its `current.md`.

The output is the ranked features as a numbered markdown table, then every
other open feature by package, then a CHECK section: an issue in the rank
file, more blocks than the limit, ranked IDs that are not open, features with
no title, and registered packages that are not checked out. A package with no
`process/` folder has no features and is not mentioned.

An unranked item is marked `[new]` when it became open after the rank file
last changed, so that it gets looked at. *Became open* is the commit that put
the file in its open folder, or the file's own time if it is not committed.
*Last changed* is the rank file's last commit, or its own time if it has
uncommitted edits.

A rank file block with a missing line, or a heading that is not an ID, raises
`RankFileError`. An issue's ID parses, so that it is reported under CHECK with
the rest of the output still printed.
"""

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from dome2.stack_registry import load_registry

OPEN_FOLDER = "process/03-features/notdone"
RANK_LIMIT = 10
RANK_FIELDS = ("Kind", "What", "Why", "Now")
ITEM_ID_PATTERN = re.compile(r"^[\w-]+/[FI]\d+$")
ISSUE_ID_PATTERN = re.compile(r"^[\w-]+/I\d+$")
PRIORITY_PATTERN = re.compile(
    r"^\*\*Priority\*{0,2}:?\*{0,2}:?\s*(High|Medium|Low)\b", re.MULTILINE
)


class RankFileError(ValueError):
    pass


@dataclass(frozen=True)
class OpenItem:
    package: str
    number: str
    title: str | None
    priority: str
    opened: datetime

    @property
    def item_id(self) -> str:
        return f"{self.package}/{self.number}"


@dataclass(frozen=True)
class RankedItem:
    heading: str
    kind: str
    what: str
    why: str
    now: str


def git_lines(repo_dir: Path, *git_args: str) -> list[str]:
    completed = subprocess.run(
        ["git", "-C", str(repo_dir), *git_args],
        capture_output=True,
        text=True,
        check=False,
    )
    return completed.stdout.splitlines()


def file_time(path: Path) -> datetime:
    return datetime.fromtimestamp(path.stat().st_mtime).astimezone()


def opened_times(package_dir: Path) -> dict[str, datetime]:
    """File name to the time of the newest commit that added it to the open folder.

    The log is limited to the open folder, so a file moved in from `deferred/`
    counts as added. Uncommitted files are absent.
    """
    log = git_lines(
        package_dir,
        "log",
        "--diff-filter=A",
        "--name-only",
        "--format=@%cI",
        "--",
        OPEN_FOLDER,
    )
    times: dict[str, datetime] = {}
    commit_time = None
    for line in log:
        if line.startswith("@"):
            commit_time = datetime.fromisoformat(line[1:])
        elif line:
            times.setdefault(Path(line).name, commit_time)
    return times


def rank_changed_time(rank_path: Path) -> datetime:
    rank_dir = rank_path.resolve().parent
    is_edited = git_lines(rank_dir, "status", "--porcelain", "--", rank_path.name)
    committed = git_lines(rank_dir, "log", "-1", "--format=%cI", "--", rank_path.name)
    if committed and not is_edited:
        return datetime.fromisoformat(committed[0])
    return file_time(rank_path)


def read_item(package: str, item_path: Path, opened: datetime | None) -> OpenItem:
    number = item_path.name.split("-")[0]
    text = item_path.read_text()
    title_match = re.search(rf"^#+\s+{number}\b[\s—:-]*(.+)$", text, re.MULTILINE)
    priority_match = PRIORITY_PATTERN.search(text)
    return OpenItem(
        package,
        number,
        title_match.group(1).strip() if title_match else None,
        priority_match.group(1) if priority_match else "",
        opened or file_time(item_path),
    )


def scan_package(package: str, src_dir: Path) -> list[OpenItem]:
    times = opened_times(src_dir / package)
    item_paths = sorted((src_dir / package / OPEN_FOLDER).glob("F[0-9]*-*.md"))
    return [read_item(package, path, times.get(path.name)) for path in item_paths]


def parse_rank_block(block: str) -> RankedItem:
    heading, *lines = block.strip().splitlines()
    if not ITEM_ID_PATTERN.match(heading):
        raise RankFileError(f"'### {heading}': expected <package>/<FNN>")
    fields = {}
    for line in lines:
        field_match = re.match(r"^- (\w+):\s*(.*)$", line)
        if field_match:
            fields[field_match.group(1)] = field_match.group(2)
    missing = [name for name in RANK_FIELDS if name not in fields]
    if missing:
        raise RankFileError(f"'### {heading}': no '- {missing[0]}:' line")
    return RankedItem(heading, *(fields[name] for name in RANK_FIELDS))


def parse_rank_file(rank_text: str) -> list[RankedItem]:
    blocks = re.split(r"^### ", rank_text, flags=re.MULTILINE)[1:]
    return [parse_rank_block(block) for block in blocks]


def closed_location(item_id: str, src_dir: Path) -> str:
    package, number = item_id.split("/")
    found = sorted((src_dir / package / "process").glob(f"*/*/{number}-*.md"))
    return f"in {found[0].parent.name}/" if found else "no such file"


def ranked_table(ranked: list[RankedItem]) -> list[str]:
    lines = [
        "| # | Item | Kind | What it is | Why it matters | Now |",
        "|---|---|---|---|---|---|",
    ]
    for rank, item in enumerate(ranked, 1):
        cells = (str(rank), item.heading, item.kind, item.what, item.why, item.now)
        lines.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
    return lines


def unranked_lines(unranked: list[OpenItem], rank_changed: datetime) -> list[str]:
    new_count = sum(item.opened > rank_changed for item in unranked)
    since = f"{new_count} new since the rank file changed on {rank_changed:%Y-%m-%d}"
    lines = [f"UNRANKED ({len(unranked)}; {since})"]
    package = None
    for item in unranked:
        if item.package != package:
            package = item.package
            lines += ["", package]
        title = item.title or "(no title found)"
        new_mark = "  [new]" if item.opened > rank_changed else ""
        lines.append(f"  {item.number:<4} {item.priority:<7} {title}{new_mark}")
    return lines


def check_lines(
    ranked: list[RankedItem], open_items: list[OpenItem], absent: list[str], src: Path
) -> list[str]:
    open_ids = {item.item_id for item in open_items}
    headings = [item.heading for item in ranked]
    issue_ids = [heading for heading in headings if ISSUE_ID_PATTERN.match(heading)]
    lines = [f"  an issue is ranked: {issue_id}" for issue_id in issue_ids]
    if len(ranked) > RANK_LIMIT:
        lines.append(f"  {len(ranked)} ranked, over the limit of {RANK_LIMIT}")
    lines += [
        f"  ranked but not open: {heading} ({closed_location(heading, src)})"
        for heading in headings
        if heading not in open_ids and heading not in issue_ids
    ]
    lines += [
        f"  no title found: {item.item_id}" for item in open_items if not item.title
    ]
    lines += [f"  not checked out: {name}" for name in absent]
    return ["", "CHECK", *lines] if lines else []


def backlog_lines(registry_path: Path, src_dir: Path, rank_path: Path) -> list[str]:
    names = [package.name for package in load_registry(registry_path)]
    absent = [name for name in names if not (src_dir / name).is_dir()]
    open_items = [item for name in names for item in scan_package(name, src_dir)]
    ranked = parse_rank_file(rank_path.read_text())
    ranked_ids = {item.heading for item in ranked}
    unranked = [item for item in open_items if item.item_id not in ranked_ids]
    package_count = len({item.package for item in open_items})
    counts = f"{len(open_items)} open features in {package_count} packages"
    return [
        f"DOME backlog: {counts}, {len(ranked)} ranked",
        "",
        *ranked_table(ranked),
        "",
        *unranked_lines(unranked, rank_changed_time(rank_path)),
        *check_lines(ranked, open_items, absent, src_dir),
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="backlog", description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--src", type=Path, required=True, help="workspace src/ dir")
    parser.add_argument("--rank", type=Path, required=True, help="the rank file")
    args = parser.parse_args(argv)
    try:
        lines = backlog_lines(args.registry, args.src.resolve(), args.rank)
    except RankFileError as error:
        print(f"backlog: {args.rank}: {error}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
