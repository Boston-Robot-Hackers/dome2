#!/usr/bin/env python3
# test_backlog.py — tests for the stack backlog printer, on a fixture tree, git mocked
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-06
# Updated: 2026-12-18
# Open Source Under MIT license

import os
from datetime import datetime
from pathlib import Path

import pytest

from dome2 import backlog
from dome2.backlog import (
    RankFileError,
    backlog_lines,
    main,
    opened_times,
    parse_rank_file,
    rank_changed_time,
    scan_package,
)

REGISTRY_TEXT = """
packages:
  - {name: dome_a, repo: git@example:dome_a.git, runs_on: robot}
  - {name: dome_b, repo: git@example:dome_b.git, runs_on: both}
  - {name: dome_msgs, repo: git@example:dome_msgs.git, runs_on: both}
  - {name: dome_gone, repo: git@example:dome_gone.git, runs_on: remote}
"""

ITEM_FILES = {
    "dome_a/process/03-features/notdone/F02-smoke.md": (
        "# F02 — Smoke test\n\n**Priority**: High\n"
    ),
    "dome_a/process/03-features/notdone/F04-patrol.md": "# F04 — Patrol\n",
    "dome_a/process/03-features/done/F01-old.md": "# F01 — Old\n",
    "dome_a/process/03-features/deferred/F03-later.md": "# F03 — Later\n",
    "dome_a/process/05-issues/open/I07-drift.md": "# I07 Odometry drifts\n",
    "dome_a/process/05-issues/closed/I06-fixed.md": "# I06 Fixed\n",
    "dome_b/process/03-features/notdone/F63-pan.md": (
        "# Feature description for feature F63\n## F63 — Pan | tilt\n"
        "**Priority**: Medium\n"
    ),
    "dome_b/process/03-features/notdone/F64-untitled.md": "No heading here.\n",
}

RANK_TEXT = """# The ranking

## Ranked

### dome_b/F63

- Kind: new
- What: Pan a|b
- Why: Because
- Now:

### dome_a/F04

- Kind: finish
- What: Patrol
- Why: Targets
- Now: Waiting
"""

BLOCK_TEMPLATE = "\n### {heading}\n\n- Kind: new\n- What: x\n- Why: y\n- Now:\n"

RANK_TIME = datetime(2026, 12, 6, 12, 0).astimezone()
BEFORE_RANK = datetime(2026, 12, 1, 12, 0).astimezone()
AFTER_RANK = datetime(2026, 12, 7, 12, 0).astimezone()


def set_time(path: Path, when: datetime) -> None:
    os.utime(path, (when.timestamp(), when.timestamp()))


@pytest.fixture
def stack(tmp_path, monkeypatch):
    """A registry, a src/ tree of item files and a rank file; git knows nothing.

    dome_msgs has no process/ folder and dome_gone is not checked out. Every
    item file is older than the rank file.
    """
    monkeypatch.setattr(backlog, "git_lines", lambda repo_dir, *git_args: [])
    registry_path = tmp_path / "packages.yaml"
    registry_path.write_text(REGISTRY_TEXT)
    src_dir = tmp_path / "src"
    for relative_path, text in ITEM_FILES.items():
        item_path = src_dir / relative_path
        item_path.parent.mkdir(parents=True, exist_ok=True)
        item_path.write_text(text)
        set_time(item_path, BEFORE_RANK)
    (src_dir / "dome_msgs").mkdir()
    rank_path = tmp_path / "backlog-rank.md"
    rank_path.write_text(RANK_TEXT)
    set_time(rank_path, RANK_TIME)
    return registry_path, src_dir, rank_path


def test_scan_finds_only_open_items(stack):
    src_dir = stack[1]
    items = scan_package("dome_a", src_dir)
    assert [item.item_id for item in items] == ["dome_a/F02", "dome_a/F04"]
    assert [item.title for item in items] == ["Smoke test", "Patrol"]
    assert [item.priority for item in items] == ["High", ""]


def test_open_issue_appears_nowhere(stack):
    assert not any("I07" in line for line in backlog_lines(*stack))


def test_priority_that_is_not_a_level_is_blank(stack):
    src_dir = stack[1]
    feature_path = src_dir / "dome_a/process/03-features/notdone/F02-smoke.md"
    feature_path.write_text("# F02 — Smoke test\n\n**Priority**: not set (user)\n")
    assert scan_package("dome_a", src_dir)[0].priority == ""


def test_title_comes_from_a_heading_of_any_level(stack):
    src_dir = stack[1]
    titles = {item.number: item.title for item in scan_package("dome_b", src_dir)}
    assert titles == {"F63": "Pan | tilt", "F64": None}


def test_ranked_table_follows_the_rank_file(stack):
    lines = backlog_lines(*stack)
    assert lines[0] == "DOME backlog: 4 open features in 2 packages, 2 ranked"
    table_rows = [line for line in lines if line.startswith("| ")][1:]
    assert table_rows == [
        "| 1 | dome_b/F63 | new | Pan a\\|b | Because |  |",
        "| 2 | dome_a/F04 | finish | Patrol | Targets | Waiting |",
    ]


def test_unranked_items_are_listed_by_package(stack):
    lines = backlog_lines(*stack)
    start = lines.index("UNRANKED (2; 0 new since the rank file changed on 2026-12-06)")
    assert lines[start + 1 : start + 7] == [
        "",
        "dome_a",
        "  F02  High    Smoke test",
        "",
        "dome_b",
        "  F64          (no title found)",
    ]


def test_check_reports_untitled_and_absent_but_not_processless(stack):
    lines = backlog_lines(*stack)
    assert lines[lines.index("CHECK") + 1 :] == [
        "  no title found: dome_b/F64",
        "  not checked out: dome_gone",
    ]
    assert not any("dome_msgs" in line for line in lines)


def test_ranked_issue_is_reported_once(stack):
    registry_path, src_dir, rank_path = stack
    rank_path.write_text(RANK_TEXT + BLOCK_TEMPLATE.format(heading="dome_a/I07"))
    lines = backlog_lines(registry_path, src_dir, rank_path)
    check = lines[lines.index("CHECK") + 1 :]
    assert [line for line in check if "dome_a/I07" in line] == [
        "  an issue is ranked: dome_a/I07"
    ]


@pytest.mark.parametrize(("block_count", "is_over"), [(10, False), (11, True)])
def test_more_blocks_than_the_limit_is_reported(stack, block_count, is_over):
    registry_path, src_dir, rank_path = stack
    extra = [f"dome_a/F{number}" for number in range(10, 8 + block_count)]
    blocks = "".join(BLOCK_TEMPLATE.format(heading=heading) for heading in extra)
    rank_path.write_text(RANK_TEXT + blocks)
    lines = backlog_lines(registry_path, src_dir, rank_path)
    assert any(f"{block_count} ranked, over" in line for line in lines) == is_over


def test_ranked_item_that_closed_is_reported(stack):
    registry_path, src_dir, rank_path = stack
    closed_block = "\n### dome_a/F01\n\n- Kind: new\n- What: x\n- Why: y\n- Now:\n"
    rank_path.write_text(RANK_TEXT + closed_block)
    lines = backlog_lines(registry_path, src_dir, rank_path)
    assert "  ranked but not open: dome_a/F01 (in done/)" in lines


def test_ranked_item_with_no_file_is_reported(stack):
    registry_path, src_dir, rank_path = stack
    unknown_block = "\n### dome_a/F99\n\n- Kind: new\n- What: x\n- Why: y\n- Now:\n"
    rank_path.write_text(RANK_TEXT + unknown_block)
    lines = backlog_lines(registry_path, src_dir, rank_path)
    assert "  ranked but not open: dome_a/F99 (no such file)" in lines


def test_item_opened_after_the_rank_file_is_marked_new(stack):
    registry_path, src_dir, rank_path = stack
    set_time(src_dir / "dome_a/process/03-features/notdone/F02-smoke.md", AFTER_RANK)
    lines = backlog_lines(registry_path, src_dir, rank_path)
    assert "UNRANKED (2; 1 new since the rank file changed on 2026-12-06)" in lines
    assert "  F02  High    Smoke test  [new]" in lines
    assert "  F64          (no title found)" in lines


def test_commit_time_decides_new_over_the_file_time(stack, monkeypatch):
    registry_path, src_dir, rank_path = stack
    log = [f"@{AFTER_RANK.isoformat()}", "", "process/03-features/notdone/F02-smoke.md"]
    monkeypatch.setattr(
        backlog,
        "git_lines",
        lambda repo_dir, *git_args: log if repo_dir.name == "dome_a" else [],
    )
    lines = backlog_lines(registry_path, src_dir, rank_path)
    assert "  F02  High    Smoke test  [new]" in lines


def test_opened_times_keeps_the_newest_add(monkeypatch):
    log = [
        f"@{AFTER_RANK.isoformat()}",
        "",
        "process/03-features/notdone/F04-patrol.md",
        f"@{BEFORE_RANK.isoformat()}",
        "",
        "process/03-features/notdone/F04-patrol.md",
        "process/03-features/notdone/F02-smoke.md",
    ]
    monkeypatch.setattr(backlog, "git_lines", lambda repo_dir, *git_args: log)
    assert opened_times(Path("dome_a")) == {
        "F04-patrol.md": AFTER_RANK,
        "F02-smoke.md": BEFORE_RANK,
    }


def test_rank_time_is_its_commit_when_unedited(stack, monkeypatch):
    rank_path = stack[2]

    def committed_and_clean(repo_dir, *git_args):
        return [] if git_args[0] == "status" else [BEFORE_RANK.isoformat()]

    monkeypatch.setattr(backlog, "git_lines", committed_and_clean)
    assert rank_changed_time(rank_path) == BEFORE_RANK


def test_rank_time_is_the_file_time_when_edited(stack, monkeypatch):
    rank_path = stack[2]

    def committed_and_edited(repo_dir, *git_args):
        is_status = git_args[0] == "status"
        return [" M backlog-rank.md"] if is_status else [BEFORE_RANK.isoformat()]

    monkeypatch.setattr(backlog, "git_lines", committed_and_edited)
    assert rank_changed_time(rank_path) == RANK_TIME


def test_block_with_a_missing_line_is_an_error():
    with pytest.raises(RankFileError, match=r"dome_a/F02.*- Why:"):
        parse_rank_file("### dome_a/F02\n\n- Kind: new\n- What: x\n- Now:\n")


def test_heading_that_is_not_an_item_is_an_error():
    with pytest.raises(RankFileError, match="Tidy up"):
        parse_rank_file("### Tidy up\n\n- Kind: fix\n- What: x\n- Why: y\n- Now:\n")


def test_main_reports_a_bad_rank_block_without_a_traceback(stack, capsys):
    registry_path, src_dir, rank_path = stack
    rank_path.write_text("### dome_a/F02\n\n- Kind: new\n- What: x\n- Now:\n")
    arguments = ["--registry", registry_path, "--src", src_dir, "--rank", rank_path]
    assert main([str(argument) for argument in arguments]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "dome_a/F02" in captured.err
    assert len(captured.err.splitlines()) == 1


def test_main_prints_and_writes_nothing(stack, capsys):
    registry_path, src_dir, rank_path = stack
    root = registry_path.parent
    before = {path: path.stat().st_mtime for path in root.rglob("*")}
    arguments = ["--registry", registry_path, "--src", src_dir, "--rank", rank_path]
    assert main([str(argument) for argument in arguments]) == 0
    assert capsys.readouterr().out.startswith("DOME backlog: 4 open features")
    assert {path: path.stat().st_mtime for path in root.rglob("*")} == before
