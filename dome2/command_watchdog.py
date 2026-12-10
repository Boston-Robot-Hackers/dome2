#!/usr/bin/env python3
# command_watchdog — when to stop a robot whose velocity commands have stopped
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-10
# Updated: 2026-12-10
# Open Source Under MIT license
"""The timing rule behind sim_cmd_watchdog, kept free of ROS so it tests alone."""


class CommandWatchdog:
    """Decide when to stop, from command times alone (no ROS)."""

    def __init__(self, timeout_s: float):
        self.timeout_s = timeout_s
        self.last_command_s: float | None = None

    def on_command(self, now_s: float) -> None:
        self.last_command_s = now_s

    def is_stop_due(self, now_s: float) -> bool:
        """True once per silence: the first check after the timeout expires."""
        if self.last_command_s is None:
            return False
        if now_s - self.last_command_s < self.timeout_s:
            return False
        self.last_command_s = None
        return True
