#!/usr/bin/env python3
# test_cmd_vel_check — the live /cmd_vel check reads publishers from topic info
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-05
# Updated: 2026-12-10
# Open Source Under MIT license
"""Check `publisher_nodes` against `ros2 topic info -v` output.

ROBOT_OUTPUT is the robot's real output from 2026-12-05 (F14's TF14.7), cut to
the lines that matter: twist_mux publishes, the base driver subscribes.
"""

from dome2.cmd_vel_check import gated, publisher_nodes

ENDPOINT = """
Node name: {name}
Node namespace: /
Topic type: geometry_msgs/msg/Twist
Endpoint type: {kind}
GID: 01.0f.05.06.b9.55.14.55.00.00.00.00.00.00.19.03
QoS profile:
  Reliability: RELIABLE
"""

ROBOT_OUTPUT = (
    "Type: geometry_msgs/msg/Twist\n\nPublisher count: 1\n"
    + ENDPOINT.format(name="twist_mux", kind="PUBLISHER")
    + "\nSubscription count: 1\n"
    + ENDPOINT.format(name="gendrv", kind="SUBSCRIPTION")
)


def test_robot_output_has_twist_mux_alone():
    assert publisher_nodes(ROBOT_OUTPUT) == ["twist_mux"]


def test_second_publisher_is_reported():
    output = ROBOT_OUTPUT + ENDPOINT.format(name="teleop", kind="PUBLISHER")
    assert publisher_nodes(output) == ["twist_mux", "teleop"]


def test_subscribers_only_means_no_publishers():
    output = "Publisher count: 0\n\nSubscription count: 1\n" + ENDPOINT.format(
        name="gendrv", kind="SUBSCRIPTION"
    )
    assert publisher_nodes(output) == []


def test_idle_docking_server_is_allowed():
    assert gated(["docking_server", "twist_mux"])


def test_other_second_publisher_fails():
    assert not gated(["twist_mux", "teleop"])


def test_docking_server_alone_fails():
    assert not gated(["docking_server"])
