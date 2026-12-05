#!/usr/bin/env python3
# launch_refusal — stop a launch file that can't start, before it includes anything
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-05
# Updated: 2026-12-05
# Open Source Under MIT license
"""The one piece of code dome2's launch files share.

A launch file that lacks a required argument logs the reason, boxed in stars
and below better_launch's banner so that it is the last thing on screen, and
shuts the launch down. It can't `sys.exit`: under better_launch's UI the
launch function runs in a worker thread, so the exit would end only that
thread. The caller returns straight after `refuse`.
"""

BOX_RULE = "*" * 72


def refuse(bl, reason: str) -> None:
    """Log why nothing is launched and shut `bl`, a BetterLaunch, down."""
    bl.logger.error(f"\n{BOX_RULE}\nNothing launched: {reason}\n{BOX_RULE}")
    bl.shutdown("nothing launched")
