#!/usr/bin/env python3
# launch_options — pure preset and option resolution shared by dome2's launchers
# Author: Pito Salas and Claude Code
# Version: 6
# Created: 2026-11-16
# Updated: 2026-12-03
# Open Source Under MIT license
"""Turns a launcher's `--preset` / `--options` into a list of subsystems.

`--options` is a space-separated string of subsystem-name prefixes ("d c vi").
`--preset` is a space-separated string of preset names; each preset in
`PRESETS` holds a token string for the robot and one for the remote computer,
so the same `--preset` on both machines starts each node once, on its side.
The selection is the union of the presets' halves and the options.

Selection is strict: an unknown or ambiguous preset or option, an empty
selection, or a missing requirement (`--map_name`, `ANTHROPIC_API_KEY`) raises
`SelectionError`, whose message lists what is allowed. Nothing is skipped
silently. No ROS imports, so both `robot.launch.py` and `remote.launch.py`
share it and it tests without a ROS runtime.
"""

from collections.abc import Mapping
from dataclasses import dataclass

# A LAUNCH_FILES entry: (package, launch file), optionally with fixed
# arguments for that subsystem, e.g. ("dome_nav", "robot.launch.py",
# {"unit": "slam"}), so one package file can serve several subsystems.
LaunchEntry = tuple[str, str] | tuple[str, str, dict[str, object]]


def entry_parts(entry: LaunchEntry) -> tuple[str, str, dict[str, object]]:
    """Split a LAUNCH_FILES entry into package, file and per-entry args.

    A two-element entry has no per-entry args. Any other length raises.
    """
    if len(entry) == 2:
        package, launch_file = entry
        return package, launch_file, {}
    package, launch_file, entry_args = entry
    return package, launch_file, entry_args


# A name the operator typed that didn't resolve, with what it matched: no
# matches means unknown, several means ambiguous.
BadName = tuple[str, list[str]]

# Presets compose: an activity is what the robot is doing, a service is
# orthogonal to it. `pad` carries voice itself because button A needs the LLM;
# `voice` brings the announcer, which speaks dome_nav's events.
PRESETS: dict[str, dict[str, str]] = {
    "pad": {"kind": "activity", "robot": "d c vo p", "remote": "vo p"},
    "explore": {"kind": "activity", "robot": "d sl n e", "remote": ""},
    "explore-split": {"kind": "activity", "robot": "d sl n", "remote": "e"},
    "semantic": {"kind": "activity", "robot": "d b sl vi se", "remote": ""},
    "dev": {"kind": "activity", "robot": "d c vi", "remote": ""},
    "drivers": {"kind": "activity", "robot": "d", "remote": ""},
    "voice": {"kind": "service", "robot": "vo a", "remote": "vo"},
    "viz": {"kind": "service", "robot": "", "remote": "vi"},
    "foxglove": {"kind": "service", "robot": "f", "remote": ""},
    "battery": {"kind": "service", "robot": "b", "remote": ""},
}

# Their launch files raise without a map name (dome_nav's slam and explorer
# units, dome_semantic's robot.launch.py).
NEEDS_MAP_NAME = {"slam", "explorer", "semantic"}

# dome_voice's LLM node on the remote computer calls the Claude API.
API_KEY_VAR = "ANTHROPIC_API_KEY"


BOX_RULE = "*" * 72


class SelectionError(ValueError):
    """The operator's selection can't be launched; the message says why."""


def boxed(message: str) -> str:
    """The message between two rules of stars, so it stands out on screen."""
    return f"\n{BOX_RULE}\n{message}\n{BOX_RULE}"


@dataclass(frozen=True)
class LaunchRequest:
    """What the operator asked one launcher for. `side` is robot or remote."""

    side: str
    preset: str
    options: str
    map_name: str


def match_names(token: str, names: list[str]) -> list[str]:
    """Names that `token` selects: an exact name, else every name it prefixes."""
    lowered = token.lower()
    if lowered in names:
        return [lowered]
    return [name for name in names if name.startswith(lowered)]


def resolve_names(tokens: str, names: list[str]) -> tuple[list[str], list[BadName]]:
    """Split a token string into the names it selects and the tokens that fail."""
    resolved, bad_names = [], []
    for token in tokens.split():
        matches = match_names(token, names)
        if len(matches) == 1:
            resolved.append(matches[0])
        else:
            bad_names.append((token, matches))
    return resolved, bad_names


def bad_name_lines(kind: str, bad_names: list[BadName]) -> list[str]:
    return [
        f"{kind} '{token}' is ambiguous: matches {', '.join(matches)}"
        if matches
        else f"{kind} '{token}' is unknown"
        for token, matches in bad_names
    ]


def allowed_lines(subsystems: list[str]) -> list[str]:
    """The presets, by kind, and this launcher's subsystems."""
    by_kind = {
        kind: ", ".join(
            name for name, preset in PRESETS.items() if preset["kind"] == kind
        )
        for kind in ("activity", "service")
    }
    return [
        f"Presets (--preset), activities: {by_kind['activity']}",
        f"Presets (--preset), services: {by_kind['service']}",
        f"Subsystems (--options, any unambiguous prefix): {', '.join(subsystems)}",
    ]


def select_subsystems(request: LaunchRequest, subsystems: list[str]) -> list[str]:
    """Resolve presets and options to subsystems, in `subsystems` order.

    Raises `SelectionError` listing every unknown or ambiguous preset and
    option together, or saying that nothing was selected for this machine.
    """
    presets, bad_presets = resolve_names(request.preset, list(PRESETS))
    preset_tokens = " ".join(PRESETS[name][request.side] for name in presets)
    chosen, bad_options = resolve_names(
        f"{preset_tokens} {request.options}", subsystems
    )
    problems = bad_name_lines("Preset", bad_presets) + bad_name_lines(
        "Option", bad_options
    )
    if not problems and not chosen:
        is_empty_half = bool(request.preset or request.options)
        problems = [
            f"Preset '{request.preset}' starts nothing on the {request.side} side"
            if is_empty_half
            else "No --preset or --options given"
        ]
    if problems:
        raise SelectionError("\n".join(problems + allowed_lines(subsystems)))
    return [name for name in subsystems if name in chosen]


def check_requirements(
    request: LaunchRequest, chosen: list[str], environ: Mapping[str, str]
) -> None:
    """Raise `SelectionError` if a chosen subsystem lacks something it needs."""
    problems = []
    needing_map = [name for name in chosen if name in NEEDS_MAP_NAME]
    if needing_map and not request.map_name:
        problems.append(f"{', '.join(needing_map)} need --map_name <name>")
    if request.side == "remote" and "voice" in chosen and not environ.get(API_KEY_VAR):
        problems.append(f"voice needs {API_KEY_VAR} set in the environment")
    if problems:
        raise SelectionError("\n".join(problems))
