#!/usr/bin/env python3
# subsystem_launcher — include the chosen subsystems' launch files
# Author: Pito Salas and Claude Code
# Version: 7
# Created: 2026-11-16
# Updated: 2026-12-03
# Open Source Under MIT license
"""The better_launch side of dome2's launchers.

`robot.launch.py` and `remote.launch.py` each declare an ordered
`LAUNCH_FILES` table (subsystem name → package and launch file, optionally
with fixed per-entry args) and call `launch_subsystems`. It resolves the
presets and options with `launch_options`, optionally asks yes/no per
subsystem, checks what the chosen subsystems need, and includes the launch
file of each one. On a bad or empty selection, or a missing requirement, it
logs the reason, boxed in stars and below better_launch's banner so that it
is the last thing on screen, and shuts down without launching anything. It can't prompt
(better_launch's UI owns the terminal) and can't `sys.exit` (the launch
function runs in a worker thread under the UI, so the exit would end only
that thread). Shutting the `BetterLaunch` instance down makes the UI quit on
its own; the exit status is then 0.
"""

import logging
import os

import click
from better_launch import BetterLaunch

from dome2.launch_options import (
    LaunchEntry,
    LaunchRequest,
    SelectionError,
    boxed,
    check_requirements,
    entry_parts,
    select_subsystems,
)


def confirmed(chosen: list[str], subsystems: list[str]) -> list[str]:
    logging.info("Confirm each subsystem:")
    return [
        name
        for name in subsystems
        if click.confirm(f"  Launch {name}?", default=name in chosen)
    ]


def launch_subsystems(
    request: LaunchRequest,
    is_interactive: bool,
    launch_files: dict[str, LaunchEntry],
):
    subsystems = list(launch_files)
    try:
        chosen = select_subsystems(request, subsystems)
        if is_interactive:
            chosen = confirmed(chosen, subsystems)
        check_requirements(request, chosen, os.environ)
    except SelectionError as error:
        # The constructor prints better_launch's banner: log after it.
        bl = BetterLaunch()
        bl.logger.error(boxed(str(error)))
        bl.shutdown("nothing launched")
        return

    bl = BetterLaunch()
    for name in chosen:
        pkg, launch_file, entry_args = entry_parts(launch_files[name])
        bl.include(pkg, launch_file, **entry_args)
