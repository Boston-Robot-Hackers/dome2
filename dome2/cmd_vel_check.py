#!/usr/bin/env python3
# cmd_vel_check — on a running stack, check that twist_mux alone publishes /cmd_vel
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-05
# Updated: 2026-12-10
# Open Source Under MIT license
"""Check, on a running robot, that `/cmd_vel` has exactly one publisher: twist_mux.

Run through the Makefile: `make check-cmd-vel`. It reads, never publishes.

twist_mux, started by base, is the only node allowed to publish `/cmd_vel`
(F14): it holds the master stop. Any other publisher bypasses the stop. The
static tests catch DOME publishers; this catches the rest, such as an outside
node started by hand.

One other publisher is allowed: Nav2's `docking_server`. Upstream
`navigation_launch.py` loads it with no `cmd_vel` remap and offers no way to
leave it out, and dome_nav keeps upstream's launch rather than a copy that
would drift (user, 2026-12-10). It publishes only during a docking action,
which nothing in DOME calls.

`ros2 topic info -v` lists each endpoint as a `Node name:` line followed, some
lines later, by its `Endpoint type:`; the parser pairs them.
"""

import subprocess
import sys

TOPIC = "/cmd_vel"
GATE_NODE = "twist_mux"
IDLE_PUBLISHERS = ("docking_server",)


def publisher_nodes(topic_info: str) -> list[str]:
    """Names of the nodes `ros2 topic info -v` lists as publishers."""
    publishers = []
    node_name = None
    for line in topic_info.splitlines():
        key, _, value = line.partition(":")
        if key == "Node name":
            node_name = value.strip()
        elif key == "Endpoint type" and value.strip() == "PUBLISHER":
            publishers.append(node_name)
    return publishers


def gated(publishers: list[str]) -> bool:
    """True if twist_mux is the only publisher, apart from known idle ones."""
    return [name for name in publishers if name not in IDLE_PUBLISHERS] == [GATE_NODE]


def main() -> int:
    topic_info = subprocess.run(
        ["ros2", "topic", "info", "-v", TOPIC],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    publishers = publisher_nodes(topic_info)
    is_gated = gated(publishers)
    print(
        f"{'OK' if is_gated else 'FAIL'}  {TOPIC} publishers: "
        f"{', '.join(publishers) or 'none'}"
    )
    return 0 if is_gated else 1


if __name__ == "__main__":
    sys.exit(main())
