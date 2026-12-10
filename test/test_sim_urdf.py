#!/usr/bin/env python3
# test_sim_urdf — the sim robot is the real robot, plus what Gazebo needs (F06)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-10
# Updated: 2026-12-10
# Open Source Under MIT license
"""Check `config/dome3_sim.urdf` against `config/dome3.urdf`.

The sim URDF is a hand-kept copy (F06, decision a). These tests fail when the
two drift apart: links, joints and joint origins must match, less the real
model's debug-marker links. They also check the plugins and topics the sim
launch relies on.
"""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

CONFIG_DIR = Path(__file__).parent.parent / "config"
REAL = ET.parse(CONFIG_DIR / "dome3.urdf").getroot()
SIM = ET.parse(CONFIG_DIR / "dome3_sim.urdf").getroot()

# Axis markers for checking frames in RViz; Gazebo has no use for them.
MARKER_LINKS = {
    "origin_marker_link",
    "imu_forward_link",
    "imu_left_link",
    "imu_up_link",
    "laser_forward_link",
    "laser_left_link",
    "laser_up_link",
}


def link_names(robot: ET.Element) -> set[str]:
    return {link.get("name") for link in robot.findall("link")}


def joints(robot: ET.Element) -> dict[str, ET.Element]:
    return {
        joint.get("name"): joint
        for joint in robot.findall("joint")
        if joint.find("child").get("link") not in MARKER_LINKS
    }


def origin(joint: ET.Element) -> list[float]:
    element = joint.find("origin")
    if element is None:
        return [0.0] * 6
    xyz = element.get("xyz", "0 0 0").split()
    rpy = element.get("rpy", "0 0 0").split()
    return [float(value) for value in xyz + rpy]


def test_same_links_less_markers():
    assert link_names(SIM) == link_names(REAL) - MARKER_LINKS


def test_same_joints():
    assert joints(SIM).keys() == joints(REAL).keys()


@pytest.mark.parametrize("name", sorted(joints(REAL)))
def test_joint_matches(name):
    real, sim = joints(REAL)[name], joints(SIM)[name]
    assert sim.get("type") == real.get("type")
    assert sim.find("parent").get("link") == real.find("parent").get("link")
    assert sim.find("child").get("link") == real.find("child").get("link")
    for sim_value, real_value in zip(origin(sim), origin(real), strict=True):
        assert math.isclose(sim_value, real_value, abs_tol=1e-6)


def plugin(name: str) -> ET.Element:
    found = [p for p in SIM.iter("plugin") if p.get("name") == name]
    assert len(found) == 1, f"{name} plugins: {len(found)}"
    return found[0]


def test_diff_drive_listens_after_the_watchdog():
    assert plugin("gz::sim::systems::DiffDrive").findtext("topic") == "/cmd_vel_base"


def test_joint_states_on_the_bridged_topic():
    joint_states = plugin("gz::sim::systems::JointStatePublisher")
    assert joint_states.findtext("topic") == "/model/dome2/joint_state"


def test_lidar_on_laser_publishes_scan():
    laser = [g for g in SIM.findall("gazebo") if g.get("reference") == "laser"]
    assert laser[0].find("sensor").findtext("topic") == "/scan"
