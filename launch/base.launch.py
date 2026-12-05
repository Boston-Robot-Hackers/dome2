#!/usr/bin/env python3
# base.launch.py — what every robot activity needs: the drivers and battery telemetry
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-05
# Updated: 2026-12-05
# Open Source Under MIT license
#
# Usage:
#   bl dome2 base.launch.py      # on the robot, first, and left running
"""Start the hardware drivers and battery telemetry on the robot.

Base runs once, before any activity file (`explore`, `semantic`, `pad`,
`dev`), and stays up across them. No other dome2 launch file starts the
drivers, so two activities can never start them twice.
"""

from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def base_launch():
    """Start the drivers and battery telemetry. Takes no arguments."""
    bl = BetterLaunch()
    bl.include("dome2", "drivers.launch.py")
    bl.include("dome_telemetry", "robot.launch.py")
