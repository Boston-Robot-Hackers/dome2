#!/usr/bin/env python3
# test_command_watchdog — the sim watchdog's timing rule (F06)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-10
# Updated: 2026-12-10
# Open Source Under MIT license
"""Check when `CommandWatchdog` says a stop is due."""

from dome2.command_watchdog import CommandWatchdog

TIMEOUT_S = 0.2


def test_no_stop_before_any_command():
    assert not CommandWatchdog(TIMEOUT_S).is_stop_due(10.0)


def test_no_stop_while_commands_keep_coming():
    watchdog = CommandWatchdog(TIMEOUT_S)
    watchdog.on_command(1.0)
    assert not watchdog.is_stop_due(1.1)


def test_stop_due_once_after_timeout():
    watchdog = CommandWatchdog(TIMEOUT_S)
    watchdog.on_command(1.0)
    assert watchdog.is_stop_due(1.25)
    assert not watchdog.is_stop_due(1.3)


def test_new_command_rearms_the_stop():
    watchdog = CommandWatchdog(TIMEOUT_S)
    watchdog.on_command(1.0)
    assert watchdog.is_stop_due(1.25)
    watchdog.on_command(2.0)
    assert watchdog.is_stop_due(2.25)
