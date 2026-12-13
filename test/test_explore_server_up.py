#!/usr/bin/env python3
# test_explore_server_up.py — the check dm explore-start and sim-go run first
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-10
# Updated: 2026-12-13
# Open Source Under MIT license
"""Run on a private ROS domain, so nothing on the network can answer."""

import pytest

pytest.importorskip("rclpy")
pytest.importorskip("dome_nav_msgs")

import rclpy
from dome_nav_msgs.action import ExploreArea
from rclpy.action import ActionServer

from dome2 import explore_server_up

TEST_DOMAIN = "77"


@pytest.fixture(autouse=True)
def private_domain(monkeypatch):
    monkeypatch.setenv("ROS_DOMAIN_ID", TEST_DOMAIN)


def test_no_server_is_not_up():
    assert explore_server_up.is_server_up(timeout_s=0.5) is False


def test_main_says_what_to_do_without_a_server(monkeypatch, capsys):
    monkeypatch.setattr(explore_server_up, "is_server_up", lambda: False)
    assert explore_server_up.main() == 1
    message = capsys.readouterr().out
    assert explore_server_up.ACTION_NAME in message
    assert TEST_DOMAIN in message
    assert "dm explore" in message
    assert "dm sim" in message


def test_a_running_server_is_up():
    context = rclpy.Context()
    rclpy.init(context=context)
    try:
        node = rclpy.create_node("stand_in_explorer", context=context)
        ActionServer(node, ExploreArea, "/explore_area", lambda goal: None)
        assert explore_server_up.is_server_up(timeout_s=5.0) is True
    finally:
        rclpy.shutdown(context=context)
