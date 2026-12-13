#!/usr/bin/env python3
# startup_trace.py — run a better_launch file, logging how its ROS 2 include travels
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-13
# Updated: 2026-12-13
# Open Source Under MIT license
"""Run a launch file as `bl` does, with extra logging for dome_nav I31 and I36.

Usage: startup_trace.py <trace-file> <include|process> <launch-file> [args...]

better_launch hands a ROS 2 include to a forked launch service through a
queue. In I31 the Nav2 include seems never to arrive. This wraps both ends of
that queue, so the trace file says how far the include got. Nothing in
better_launch or dome_nav is edited. On SIGUSR1 every thread's stack, in the
launcher and in the forked service, goes to the trace file too.

With `process`, dome_nav's ROS 2 includes run as `ros2 launch` processes of
their own: the fallback for I31.
"""

import faulthandler
import os
import runpy
import signal
import sys
import threading
import time

from better_launch import BetterLaunch
from better_launch.elements import Ros2LaunchWrapper

STUCK_CHECK_S = 5.0


class Trace:
    def __init__(self, path: str):
        # Line-buffered and opened before the fork, so both processes append.
        self.stream = open(path, "a", buffering=1, encoding="utf-8")  # noqa: SIM115
        faulthandler.register(signal.SIGUSR1, file=self.stream, all_threads=True)

    def log(self, text: str) -> None:
        self.stream.write(f"{time.time():.3f} pid={os.getpid()} {text}\n")


def watch_include_queue(trace: Trace) -> None:
    """Log when an include is queued, sent, and received by the service."""
    original_init = Ros2LaunchWrapper.__init__
    original_queue_actions = Ros2LaunchWrapper.queue_ros2_actions

    def traced_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        action_queue = self._launch_action_queue
        receive = action_queue.get

        def traced_get(*get_args, **get_kwargs):
            trace.log("service: waiting for an include")
            description = receive(*get_args, **get_kwargs)
            trace.log("service: include received")
            return description

        action_queue.get = traced_get
        action_queue._on_queue_feeder_error = lambda error, _: trace.log(
            f"launcher: include NOT sent: {error!r}"
        )

    def traced_queue_actions(self, *actions):
        original_queue_actions(self, *actions)
        trace.log(f"launcher: include queued, service pid {self.pid}")
        threading.Timer(
            STUCK_CHECK_S, log_queue_state, (trace, self._launch_action_queue)
        ).start()

    Ros2LaunchWrapper.__init__ = traced_init
    Ros2LaunchWrapper.queue_ros2_actions = traced_queue_actions


def log_queue_state(trace: Trace, action_queue) -> None:
    feeder = action_queue._thread
    trace.log(
        f"launcher: after {STUCK_CHECK_S:.0f} s: unsent={len(action_queue._buffer)} "
        f"sender_alive={feeder is not None and feeder.is_alive()} "
        f"unread_in_pipe={action_queue._reader.poll()}"
    )


def include_as_process(trace: Trace) -> None:
    """Start each ROS 2 launch file as its own `ros2 launch` process."""

    def start(self, file_path: str, **launch_args):
        trace.log(f"launcher: own process for {os.path.basename(file_path)}")
        arguments = [
            f"{key}:={self._value_to_yaml(value)}"
            for key, value in launch_args.items()
            if value not in (None, "")
        ]
        self.process(
            ["ros2", "launch", "--noninteractive", file_path, *arguments],
            name=f"ros2_launch_{os.path.basename(file_path).split('.')[0]}",
        )

    BetterLaunch._include_ros2_launchfile = start


def main():
    trace_path, start_mode, launch_file, *launch_args = sys.argv[1:]
    trace = Trace(trace_path)
    if start_mode == "process":
        include_as_process(trace)
    elif start_mode == "include":
        watch_include_queue(trace)
    else:
        raise SystemExit(f"start mode {start_mode!r} is not include or process")
    sys.argv = [launch_file, *launch_args]
    runpy.run_path(launch_file, run_name="__main__")


if __name__ == "__main__":
    main()
