#!/usr/bin/env python3
# test_cmd_vel_gate — every DOME velocity source goes through twist_mux (F14)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-05
# Updated: 2026-12-05
# Open Source Under MIT license
"""Static checks that twist_mux, in base, is the only way to `/cmd_vel`.

Every registered package checked out next to dome2 is scanned; sim and test
files are left out. A Twist publisher is found three ways:

- in code, `create_publisher(Twist, topic)`, with a module constant resolved;
- in a launch file, a `cmd_vel` remap's target;
- in a config file, a `cmd_vel_out_topic` value (Nav2's collision monitor).

Each must be one of twist_mux's inputs, and each input and lock must have a
publisher, so a source and twist_mux can't drift apart in a partial pull.
Only twist_mux, started by dome2's drivers, is remapped onto `/cmd_vel`.
The live counterpart is `make check-cmd-vel`.
"""

import ast
import re
from functools import cache
from pathlib import Path

import pytest
import yaml

from dome2.stack_registry import load_registry

REPO_DIR = Path(__file__).parent.parent
SRC_DIR = REPO_DIR.parent
REGISTERED = [p.name for p in load_registry(REPO_DIR / "stack" / "packages.yaml")]
CHECKED_OUT = [name for name in REGISTERED if (SRC_DIR / name).is_dir()]
SKIPPED_DIRS = {"build", "install", "log", "test"}
DRIVERS = Path("dome2") / "launch" / "drivers.launch.py"

MUX = yaml.safe_load((REPO_DIR / "config" / "twist_mux.yaml").read_text())["twist_mux"][
    "ros__parameters"
]


def bare(topic: str) -> str:
    return topic.lstrip("/")


INPUTS = {bare(entry["topic"]) for entry in MUX["topics"].values()}
LOCKS = {bare(entry["topic"]) for entry in MUX["locks"].values()}


def package_files(pattern: str) -> list[Path]:
    """Files matching pattern in the checked-out packages, minus sim and test.

    Hidden directories, such as a tool's virtualenv, are left out too.
    """
    found = []
    for name in CHECKED_OUT:
        for path in sorted((SRC_DIR / name).glob(pattern)):
            parts = path.relative_to(SRC_DIR / name).parts
            is_hidden = any(part.startswith(".") for part in parts)
            if not (SKIPPED_DIRS & set(parts) or is_hidden or "sim" in path.name):
                found.append(path)
    return found


def module_constants(tree: ast.Module) -> dict[str, object]:
    """Module-level names bound to a literal; other assignments are left out."""
    constants = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        try:
            value = ast.literal_eval(node.value)
        except ValueError:
            continue
        for target in node.targets:
            if isinstance(target, ast.Name):
                constants[target.id] = value
    return constants


def resolve(node: ast.expr, constants: dict[str, object], path: Path) -> object:
    """A literal, or a module constant named by node; anything else is an error."""
    if isinstance(node, ast.Name) and node.id in constants:
        return constants[node.id]
    try:
        return ast.literal_eval(node)
    except ValueError:
        raise ValueError(f"{path}: can't resolve {ast.unparse(node)}") from None


def calls(tree: ast.Module, method: str) -> list[ast.Call]:
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == method
    ]


@cache
def code_publishers(msg_type: str) -> list[tuple[str, Path]]:
    """(topic, file) for each `create_publisher(msg_type, topic)` in code."""
    found = []
    for path in package_files("**/*.py"):
        tree = ast.parse(path.read_text())
        constants = module_constants(tree)
        for call in calls(tree, "create_publisher"):
            type_arg = call.args[0]
            if isinstance(type_arg, ast.Name) and type_arg.id == msg_type:
                topic = resolve(call.args[1], constants, path)
                found.append((bare(topic), path))
    return found


@cache
def launch_remaps() -> list[tuple[str, str, Path]]:
    """(from, to, file) for each remap in a launch file."""
    found = []
    for path in package_files("**/launch/*.launch.py"):
        tree = ast.parse(path.read_text())
        constants = module_constants(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "remaps":
                remaps = resolve(node.value, constants, path)
                found += [(bare(old), bare(new), path) for old, new in remaps.items()]
    return found


def config_out_topics(mapping: object) -> list[str]:
    """Every `cmd_vel_out_topic` value in a parsed YAML document."""
    if not isinstance(mapping, dict):
        return []
    found = (
        [bare(mapping["cmd_vel_out_topic"])] if "cmd_vel_out_topic" in mapping else []
    )
    for value in mapping.values():
        found += config_out_topics(value)
    return found


@cache
def twist_publishers() -> list[tuple[str, Path]]:
    """(topic, file) for every Twist publisher the scan finds."""
    from_launch = [
        (new, path) for old, new, path in launch_remaps() if old == "cmd_vel"
    ]
    from_config = [
        (topic, path)
        for path in package_files("**/config/*.yaml")
        for topic in config_out_topics(yaml.safe_load(path.read_text()))
    ]
    return code_publishers("Twist") + from_launch + from_config


def test_every_twist_publisher_uses_a_mux_input():
    offenders = [
        f"{path.relative_to(SRC_DIR)}: {topic}"
        for topic, path in twist_publishers()
        if topic not in INPUTS
    ]
    assert offenders == []


@pytest.mark.skipif(
    CHECKED_OUT != REGISTERED, reason="needs every registered package checked out"
)
def test_every_mux_input_and_lock_has_a_publisher():
    twist_topics = {topic for topic, _ in twist_publishers()}
    bool_topics = {topic for topic, _ in code_publishers("Bool")}
    assert INPUTS - twist_topics == set()
    assert LOCKS - bool_topics == set()


def test_only_twist_mux_is_remapped_onto_cmd_vel():
    onto_cmd_vel = [
        (old, path.relative_to(SRC_DIR))
        for old, new, path in launch_remaps()
        if new == "cmd_vel"
    ]
    assert onto_cmd_vel == [("cmd_vel_out", DRIVERS)]


def test_only_drivers_starts_twist_mux():
    starters = [
        path.relative_to(SRC_DIR)
        for path in package_files("**/launch/*.launch.py")
        for call in calls(ast.parse(path.read_text()), "node")
        if call.args and ast.literal_eval(call.args[0]) == "twist_mux"
    ]
    assert starters == [DRIVERS]


def test_stop_outranks_the_lock_which_outranks_every_other_input():
    lock_priority = MUX["locks"]["stop"]["priority"]
    stop_priority = MUX["topics"]["stop"]["priority"]
    others = [
        entry["priority"] for name, entry in MUX["topics"].items() if name != "stop"
    ]
    assert stop_priority > lock_priority > max(others)


def test_readme_driving_table_lists_every_input_and_lock():
    driving = (REPO_DIR / "README.md").read_text().split("\n### Driving\n", 1)[1]
    section = driving.split("\n## ", 1)[0]
    listed = {
        bare(topic) for topic in re.findall(r"^\| `(/\w+)`", section, re.MULTILINE)
    }
    assert listed == INPUTS | LOCKS
