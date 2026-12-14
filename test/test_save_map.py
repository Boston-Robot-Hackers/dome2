#!/usr/bin/env python3
# test_save_map.py — what dm save-map says about how a save ended
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-14
# Updated: 2026-12-14
# Open Source Under MIT license
"""The pure parts always; the ROS part on a private domain with a stand-in.

The stand-in plays slam_manager: it answers `/dome_nav/save_map` at once and
publishes the ending of the save on `/dome_nav/events` afterwards.
"""

import json
import threading

import pytest

pytest.importorskip("rclpy")

import rclpy
from rclpy.executors import SingleThreadedExecutor
from std_msgs.msg import String
from std_srvs.srv import Trigger

from dome2 import save_map

TEST_DOMAIN = "78"


def row(event: str, **fields) -> str:
    return json.dumps({"source": "slam_manager", "event": event, **fields})


def test_a_saved_row_ends_a_save():
    assert save_map.outcome(row("map_saved", map_name="k"))["event"] == "map_saved"


def test_a_failed_row_ends_a_save():
    assert save_map.outcome(row("map_save_failed"))["event"] == "map_save_failed"


@pytest.mark.parametrize(
    "payload", [row("map_loaded"), row("goal_reached"), "not json", "[1, 2]"]
)
def test_other_rows_do_not_end_a_save(payload):
    assert save_map.outcome(payload) is None


def test_saved_says_what_is_vouched_for_and_what_is_not():
    status, line = save_map.describe(json.loads(row("map_saved", map_name="k")))
    assert status == 0
    assert "k" in line
    assert "pose graph" in line
    assert ".pgm" in line  # not reported


def test_failed_says_why():
    failed = row("map_save_failed", map_name="k", reason="slam_toolbox stopped")
    status, line = save_map.describe(json.loads(failed))
    assert status == 1
    assert "FAILED" in line
    assert "slam_toolbox stopped" in line


class StandInSlamManager:
    """Answers the save request, then publishes `ending` after `delay_s`."""

    def __init__(self, ending: str | None, reply_ok: bool = True, delay_s: float = 0.3):
        self.context = rclpy.Context()
        rclpy.init(context=self.context)
        self.node = rclpy.create_node("stand_in_slam_manager", context=self.context)
        self.ending = ending
        self.reply_ok = reply_ok
        self.delay_s = delay_s
        self.events = self.node.create_publisher(String, save_map.EVENTS_TOPIC, 10)
        self.node.create_service(Trigger, save_map.SERVICE, self.on_request)
        self.executor = SingleThreadedExecutor(context=self.context)
        self.executor.add_node(self.node)
        self.thread = threading.Thread(target=self.executor.spin, daemon=True)
        self.thread.start()

    def on_request(self, request, response):
        response.success = self.reply_ok
        response.message = "save started" if self.reply_ok else "no map yet"
        if self.ending is not None and self.reply_ok:
            timer = threading.Timer(self.delay_s, self.publish_ending)
            timer.start()
        return response

    def publish_ending(self):
        self.events.publish(String(data=self.ending))

    def close(self):
        self.executor.shutdown()
        self.node.destroy_node()
        rclpy.shutdown(context=self.context)


@pytest.fixture(autouse=True)
def private_domain(monkeypatch):
    monkeypatch.setenv("ROS_DOMAIN_ID", TEST_DOMAIN)


@pytest.fixture
def stand_in():
    made = []

    def make(*args, **kwargs):
        made.append(StandInSlamManager(*args, **kwargs))

    yield make
    for each in made:
        each.close()


def test_no_slam_manager_says_what_to_start():
    status, line = save_map.ask_for_save(timeout_s=1.0, service_wait_s=0.5)
    assert status == 1
    assert save_map.SERVICE in line
    assert TEST_DOMAIN in line
    assert "dm slam" in line


def test_a_save_that_ends_well_is_reported(stand_in):
    stand_in(row("map_saved", map_name="k"))
    status, line = save_map.ask_for_save(timeout_s=5.0, service_wait_s=5.0)
    assert status == 0
    assert "Saved" in line


def test_a_save_that_fails_is_reported_as_failed(stand_in):
    stand_in(row("map_save_failed", map_name="k", reason="serialize_map unavailable"))
    status, line = save_map.ask_for_save(timeout_s=5.0, service_wait_s=5.0)
    assert status == 1
    assert "serialize_map unavailable" in line


def test_a_save_that_is_never_reported_says_so_and_does_not_claim_success(stand_in):
    stand_in(None)
    status, line = save_map.ask_for_save(timeout_s=1.0, service_wait_s=5.0)
    assert status == 2
    assert "Saved" not in line
    assert "no result" in line


def test_a_save_that_is_not_started_says_why(stand_in):
    stand_in(None, reply_ok=False)
    status, line = save_map.ask_for_save(timeout_s=1.0, service_wait_s=5.0)
    assert status == 1
    assert "no map yet" in line


def test_names_match_dome_nav_s():
    events = pytest.importorskip("dome_nav.explore_events")
    manager = pytest.importorskip("dome_nav.slam_manager_node")
    assert save_map.EVENTS_TOPIC == events.EVENTS_TOPIC
    assert save_map.SERVICE == manager.SAVE_MAP_SERVICE
