#!/usr/bin/env python3
# test_packaging.py — checks on the metadata setup.py gives colcon
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-04
# Updated: 2026-12-04
# Open Source Under MIT license
"""colcon test picks its runner from setup.py's "test" extra.

Without pytest there it falls back to unittest, which finds none of these tests.
"""

import runpy
from pathlib import Path

import setuptools

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_setup_declares_pytest_so_colcon_test_uses_it(monkeypatch):
    setup_kwargs = {}
    monkeypatch.setattr(setuptools, "setup", setup_kwargs.update)
    monkeypatch.chdir(REPO_ROOT)

    runpy.run_path("setup.py")

    assert "pytest" in setup_kwargs["extras_require"]["test"]
