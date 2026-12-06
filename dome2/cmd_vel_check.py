#!/usr/bin/env python3
# cmd_vel_check — on a running stack, check that twist_mux alone publishes /cmd_vel
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-05
# Updated: 2026-12-05
# Open Source Under MIT license
"""Check, on a running robot, that `/cmd_vel` has exactly one publisher: twist_mux.

Run through the Makefile: `make check-cmd-vel`. It reads, never publishes.

twist_mux, started by base, is the only node allowed to publish `/cmd_vel`
(F14): it holds the master stop. Any other publisher bypasses the stop. The
static tests catch DOME publishers; this catches the rest, such as an outside
node started by hand.

`ros2 topic info -v` lists each endpoint as a `Node name:` line followed, some
lines later, by its `Endpoint type:`; the parser pairs them.
"""

import subprocess
import sys

TOPIC = "/cmd_vel"
GATE_NODE = "twist_mux"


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


def main() -> int:
    topic_info = subprocess.run(
        ["ros2", "topic", "info", "-v", TOPIC],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    publishers = publisher_nodes(topic_info)
    is_gated = publishers == [GATE_NODE]
    print(
        f"{'OK' if is_gated else 'FAIL'}  {TOPIC} publishers: "
        f"{', '.join(publishers) or 'none'}"
    )
    return 0 if is_gated else 1


if __name__ == "__main__":
    sys.exit(main())
