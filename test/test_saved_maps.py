#!/usr/bin/env python3
# test_saved_maps.py — what dm maps, dm slam and dm nav2 say about saved maps
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license

import sys

import pytest

from dome2 import saved_maps


@pytest.fixture
def maps(tmp_path, monkeypatch):
    """The empty folder dome_nav saves maps in, under a temporary DOME_HOME."""
    monkeypatch.setenv("DOME_HOME", str(tmp_path))
    folder = tmp_path / "slam_maps"
    folder.mkdir()
    return folder


def save(folder, *names):
    for name in names:
        (folder / name).write_text("")


def run_main(monkeypatch, *arguments) -> int:
    monkeypatch.setattr(sys, "argv", ["saved_maps", *arguments])
    return saved_maps.main()


def test_each_map_is_listed_once(maps, monkeypatch, capsys):
    save(maps, "k.yaml", "k.pgm", "k.posegraph", "k.rooms.yaml", "den.yaml")
    assert run_main(monkeypatch, "list") == 0
    assert capsys.readouterr().out.split() == ["den", "k"]


def test_no_maps_is_not_an_error(maps, monkeypatch):
    assert saved_maps.map_names() == []
    assert run_main(monkeypatch, "list") == 0


def test_slam_continues_only_a_map_with_a_pose_graph(maps, monkeypatch):
    save(maps, "k.yaml")
    assert not saved_maps.is_continued("k")
    assert run_main(monkeypatch, "slam", "k") == 0
    save(maps, "k.posegraph")
    assert saved_maps.is_continued("k")
    assert run_main(monkeypatch, "slam", "k") == 0


@pytest.mark.parametrize(
    ("saved", "missing"),
    [
        ((), ["k.posegraph", "k.data"]),
        (("k.data",), ["k.posegraph"]),
        (("k.posegraph",), ["k.data"]),
        (("k.posegraph", "k.data"), []),
    ],
)
def test_nav2_needs_both_files_to_resume(maps, monkeypatch, saved, missing):
    save(maps, *saved)
    assert saved_maps.missing_files("k") == missing
    assert run_main(monkeypatch, "nav2", "k") == (1 if missing else 0)
