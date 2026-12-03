#!/usr/bin/env python3
# test_launch_selection.py — tests for the launchers' preset and option logic
# Author: Pito Salas and Claude Code
# Version: 11
# Created: 2026-11-16
# Updated: 2026-12-03
# Open Source Under MIT license

import ast
import inspect
from pathlib import Path
from unittest.mock import Mock

import pytest
from conftest import install_better_launch_stub

from dome2.launch_options import (
    API_KEY_VAR,
    BOX_RULE,
    NEEDS_MAP_NAME,
    PRESETS,
    LaunchRequest,
    SelectionError,
    boxed,
    check_requirements,
    entry_parts,
    match_names,
    resolve_names,
    select_subsystems,
)

LAUNCH_DIR = Path(__file__).parent.parent / "launch"

ROBOT_SUBSYSTEMS = [
    "drivers",
    "slam",
    "nav2",
    "explorer",
    "announcer",
    "control",
    "vision",
    "semantic",
    "voice",
    "foxglove",
    "battery",
    "pad",
]
REMOTE_SUBSYSTEMS = ["viz", "voice", "pad", "slam", "explorer"]
SIDES = {"robot": ROBOT_SUBSYSTEMS, "remote": REMOTE_SUBSYSTEMS}


def robot_tokens(options_str):
    return resolve_names(options_str, ROBOT_SUBSYSTEMS)


def selected(side, preset="", options=""):
    request = LaunchRequest(side, preset, options, "")
    return select_subsystems(request, SIDES[side])


class TestResolveNames:
    def test_exact_match(self):
        assert robot_tokens("drivers") == (["drivers"], [])

    def test_prefix_match(self):
        assert robot_tokens("d c f b p a")[0] == [
            "drivers",
            "control",
            "foxglove",
            "battery",
            "pad",
            "announcer",
        ]

    def test_disambiguating_prefix(self):
        assert robot_tokens("vi vo")[0] == ["vision", "voice"]

    def test_uppercase_token_matches(self):
        assert robot_tokens("D")[0] == ["drivers"]

    def test_ambiguous_is_reported_with_its_matches(self):
        assert robot_tokens("v") == ([], [("v", ["vision", "voice"])])

    def test_unknown_is_reported_with_no_matches(self):
        assert robot_tokens("xyz") == ([], [("xyz", [])])

    def test_empty_string(self):
        assert robot_tokens("") == ([], [])

    def test_multiple_tokens_keep_order(self):
        assert robot_tokens("f c")[0] == ["foxglove", "control"]

    def test_every_bad_token_is_reported(self):
        resolved, bad_names = robot_tokens("c xyz f v")
        assert resolved == ["control", "foxglove"]
        assert [token for token, _ in bad_names] == ["xyz", "v"]

    def test_exact_name_wins_over_longer_names(self):
        assert match_names("explore", list(PRESETS)) == ["explore"]
        assert match_names("explore-s", list(PRESETS)) == ["explore-split"]
        assert match_names("exp", list(PRESETS)) == ["explore", "explore-split"]


class TestSelectSubsystems:
    def test_options_alone(self):
        assert selected("robot", options="c d") == ["drivers", "control"]

    def test_preset_takes_its_sides_half(self):
        assert selected("robot", "explore-split") == ["drivers", "slam", "nav2"]
        assert selected("remote", "explore-split") == ["explorer"]

    def test_preset_prefix(self):
        assert selected("robot", "sem") == selected("robot", "semantic")

    def test_presets_compose(self):
        assert selected("remote", "explore-split voice viz") == [
            "viz",
            "voice",
            "explorer",
        ]

    def test_shared_subsystem_is_selected_once(self):
        assert selected("robot", "pad voice").count("voice") == 1

    def test_voice_brings_the_announcer_on_the_robot(self):
        assert selected("robot", "voice") == ["announcer", "voice"]
        assert selected("remote", "voice") == ["voice"]

    def test_options_add_to_the_preset(self):
        assert selected("robot", "dev", "b") == [
            "drivers",
            "control",
            "vision",
            "battery",
        ]

    def test_empty_half_is_fine_next_to_a_full_one(self):
        assert selected("robot", "explore viz") == selected("robot", "explore")

    @pytest.mark.parametrize(
        ("preset", "options", "expected_in_message"),
        [
            ("bogus", "", ["bogus"]),  # unknown preset
            ("exp", "", ["exp", "explore-split"]),  # ambiguous preset
            ("", "d zz v", ["zz", "'v'", "vision"]),  # unknown + ambiguous options
            ("bogus", "zz", ["bogus", "zz"]),  # both kinds together
        ],
    )
    def test_bad_names_raise_and_list_what_is_allowed(
        self, preset, options, expected_in_message
    ):
        with pytest.raises(SelectionError) as raised:
            selected("robot", preset, options)
        message = str(raised.value)
        assert all(text in message for text in expected_in_message)
        assert all(name in message for name in list(PRESETS) + ROBOT_SUBSYSTEMS)

    def test_no_selection_raises_and_lists_what_is_allowed(self):
        with pytest.raises(SelectionError) as raised:
            selected("remote")
        message = str(raised.value)
        assert all(name in message for name in list(PRESETS) + REMOTE_SUBSYSTEMS)

    def test_preset_with_nothing_for_this_side_raises(self):
        with pytest.raises(SelectionError, match="semantic"):
            selected("remote", "semantic")

    def test_robot_token_is_unknown_on_remote(self):
        with pytest.raises(SelectionError):
            selected("remote", options="d")


def requirement_error(side, chosen, map_name="", environ=None):
    request = LaunchRequest(side, "", "", map_name)
    with pytest.raises(SelectionError) as raised:
        check_requirements(request, chosen, environ or {})
    return str(raised.value)


class TestCheckRequirements:
    @pytest.mark.parametrize("subsystem", sorted(NEEDS_MAP_NAME))
    def test_missing_map_name_raises(self, subsystem):
        assert subsystem in requirement_error("robot", ["drivers", subsystem])

    def test_map_name_given_passes(self):
        request = LaunchRequest("robot", "", "", "attic")
        check_requirements(request, ["drivers", "slam", "semantic"], {})

    def test_no_map_needed_passes(self):
        request = LaunchRequest("robot", "", "", "")
        check_requirements(request, ["drivers", "control", "voice"], {})

    def test_remote_voice_without_api_key_raises(self):
        assert API_KEY_VAR in requirement_error("remote", ["voice"])

    def test_remote_voice_with_empty_api_key_raises(self):
        assert requirement_error("remote", ["voice"], environ={API_KEY_VAR: ""})

    def test_remote_voice_with_api_key_passes(self):
        request = LaunchRequest("remote", "", "", "")
        check_requirements(request, ["viz", "voice"], {API_KEY_VAR: "set"})

    def test_remote_without_voice_needs_no_key(self):
        request = LaunchRequest("remote", "", "", "")
        check_requirements(request, ["viz", "pad"], {})

    def test_every_missing_requirement_is_reported(self):
        message = requirement_error("remote", ["voice", "explorer"])
        assert API_KEY_VAR in message
        assert "explorer" in message


class TestBoxed:
    def test_message_sits_between_two_rules(self):
        assert boxed("one\ntwo").split("\n") == ["", BOX_RULE, "one", "two", BOX_RULE]


class TestEntryParts:
    def test_two_element_entry_has_no_args(self):
        assert entry_parts(("dome_viz", "remote.launch.py")) == (
            "dome_viz",
            "remote.launch.py",
            {},
        )

    def test_three_element_entry_keeps_its_args(self):
        entry = ("dome_nav", "robot.launch.py", {"unit": "slam"})
        assert entry_parts(entry) == ("dome_nav", "robot.launch.py", {"unit": "slam"})

    def test_other_lengths_raise(self):
        with pytest.raises(ValueError):
            entry_parts(("dome_nav",))


UNIT_LAUNCH_FILES = {
    "slam": ("dome_nav", "robot.launch.py", {"unit": "slam"}),
    "nav2": ("dome_nav", "robot.launch.py", {"unit": "nav2"}),
    "viz": ("dome_viz", "remote.launch.py"),
}


@pytest.fixture
def launcher(monkeypatch):
    """subsystem_launcher with BetterLaunch mocked and no API key set."""
    install_better_launch_stub()
    from dome2 import subsystem_launcher

    monkeypatch.delenv(API_KEY_VAR, raising=False)
    bl_class = Mock()
    monkeypatch.setattr(subsystem_launcher, "BetterLaunch", bl_class)
    return subsystem_launcher, bl_class.return_value


def included_calls(launcher, options, map_name="attic"):
    """Run launch_subsystems on UNIT_LAUNCH_FILES; return its include calls."""
    subsystem_launcher, bl_instance = launcher
    request = LaunchRequest("robot", "", options, map_name)
    subsystem_launcher.launch_subsystems(request, False, UNIT_LAUNCH_FILES)
    return [(c.args, c.kwargs) for c in bl_instance.include.call_args_list]


class TestLaunchSubsystemsIncludes:
    """Selected subsystems are included with their per-entry args, if any."""

    def test_per_entry_args_reach_include(self, launcher):
        assert included_calls(launcher, "sl") == [
            (("dome_nav", "robot.launch.py"), {"unit": "slam"})
        ]

    def test_two_element_entry_includes_without_args(self, launcher):
        assert included_calls(launcher, "vi") == [
            (("dome_viz", "remote.launch.py"), {})
        ]

    def test_same_file_serves_two_subsystems(self, launcher):
        assert included_calls(launcher, "sl n") == [
            (("dome_nav", "robot.launch.py"), {"unit": "slam"}),
            (("dome_nav", "robot.launch.py"), {"unit": "nav2"}),
        ]

    def test_unselected_entries_are_not_included(self, launcher):
        assert [args for args, _ in included_calls(launcher, "n")] == [
            ("dome_nav", "robot.launch.py")
        ]

    def test_repeated_token_includes_once(self, launcher):
        assert len(included_calls(launcher, "n n nav2")) == 1


REFUSED = [
    ("robot", "", "", ""),  # no selection
    ("robot", "", "n zz", ""),  # one bad option among good ones
    ("robot", "bogus", "n", ""),  # bad preset
    ("robot", "viz", "", ""),  # preset with nothing for this side
    ("robot", "", "sl n", ""),  # slam without a map name
    ("remote", "voice", "", ""),  # LLM node without an API key
]


class TestLaunchSubsystemsRefusals:
    """A refused selection shuts down and includes nothing at all."""

    # sys.exit would end only the UI's worker thread, so the launcher shuts
    # the BetterLaunch instance down, which makes the UI quit.
    @pytest.mark.parametrize(("side", "preset", "options", "map_name"), REFUSED)
    def test_shuts_down_without_launching(
        self, launcher, side, preset, options, map_name
    ):
        subsystem_launcher, bl_instance = launcher
        launch_files = dict(UNIT_LAUNCH_FILES, voice=("dome_voice", "remote.launch.py"))
        request = LaunchRequest(side, preset, options, map_name)
        subsystem_launcher.launch_subsystems(request, False, launch_files)
        bl_instance.shutdown.assert_called_once()
        bl_instance.include.assert_not_called()

    def test_reason_is_logged_before_the_shutdown(self, launcher):
        subsystem_launcher, bl_instance = launcher
        request = LaunchRequest("robot", "", "zz", "")
        subsystem_launcher.launch_subsystems(request, False, UNIT_LAUNCH_FILES)
        called = [call[0] for call in bl_instance.method_calls]
        assert called == ["logger.error", "shutdown"]
        logged = bl_instance.logger.error.call_args.args[0]
        assert "zz" in logged
        assert logged.count(BOX_RULE) == 2

    def test_no_selection_shuts_down_even_when_interactive(self, launcher):
        subsystem_launcher, bl_instance = launcher
        request = LaunchRequest("robot", "", "", "")
        subsystem_launcher.launch_subsystems(request, True, UNIT_LAUNCH_FILES)
        bl_instance.shutdown.assert_called_once()
        bl_instance.include.assert_not_called()


class TestPresetTable:
    """Convention: the table can't name a subsystem its side doesn't have."""

    @pytest.mark.parametrize("name", list(PRESETS))
    def test_kind_is_activity_or_service(self, name):
        assert PRESETS[name]["kind"] in {"activity", "service"}

    @pytest.mark.parametrize("name", list(PRESETS))
    def test_every_token_resolves_on_its_side(self, name, robot_launch, remote_launch):
        launchers = {"robot": robot_launch, "remote": remote_launch}
        for side, launch_module in launchers.items():
            _, bad_names = resolve_names(PRESETS[name][side], launch_module.SUBSYSTEMS)
            assert bad_names == [], side

    @pytest.mark.parametrize("name", list(PRESETS))
    def test_starts_something_somewhere(self, name):
        assert PRESETS[name]["robot"] or PRESETS[name]["remote"]

    # voice and pad are different nodes under one name on the two sides; any
    # other subsystem on both sides of one preset would start a node twice.
    @pytest.mark.parametrize("name", list(PRESETS))
    def test_no_node_starts_on_both_sides(self, name):
        on_robot, _ = resolve_names(PRESETS[name]["robot"], ROBOT_SUBSYSTEMS)
        on_remote, _ = resolve_names(PRESETS[name]["remote"], REMOTE_SUBSYSTEMS)
        assert set(on_robot) & set(on_remote) <= {"voice", "pad"}

    def test_needs_map_names_are_real_subsystems(self):
        assert NEEDS_MAP_NAME <= set(ROBOT_SUBSYSTEMS)


class TestRobotLaunch:
    def test_subsystems_match_launch_table(self, robot_launch):
        assert robot_launch.SUBSYSTEMS == ROBOT_SUBSYSTEMS

    def test_every_token_prefix_resolves(self, robot_launch):
        resolved, _ = robot_tokens("d sl n e a c vi se vo f b p")
        assert resolved == robot_launch.SUBSYSTEMS

    def test_dome_nav_units_share_one_file(self, robot_launch):
        files = {
            name: robot_launch.LAUNCH_FILES[name]
            for name in ("slam", "nav2", "explorer", "announcer")
        }
        assert files == {
            name: ("dome_nav", "robot.launch.py", {"unit": name}) for name in files
        }

    def test_pad_runs_dome_pads_robot_file(self, robot_launch):
        assert robot_launch.LAUNCH_FILES["pad"] == ("dome_pad", "robot.launch.py")


class TestRemoteLaunch:
    def test_remote_subsystems(self, remote_launch):
        assert remote_launch.SUBSYSTEMS == REMOTE_SUBSYSTEMS
        assert remote_launch.LAUNCH_FILES["viz"] == (
            "dome_viz",
            "remote.launch.py",
            {"teleop": True},
        )
        assert remote_launch.LAUNCH_FILES["voice"] == (
            "dome_voice",
            "remote.launch.py",
        )
        assert remote_launch.LAUNCH_FILES["pad"] == ("dome_pad", "remote.launch.py")

    def test_dome_nav_units_use_its_remote_file(self, remote_launch):
        assert remote_launch.LAUNCH_FILES["explorer"] == (
            "dome_nav",
            "remote.launch.py",
            {"unit": "explorer"},
        )

    def test_nav2_is_robot_only(self, robot_launch, remote_launch):
        assert "nav2" in robot_launch.SUBSYSTEMS
        assert "nav2" not in remote_launch.SUBSYSTEMS

    def test_vi_vo_and_p_resolve(self, remote_launch):
        assert resolve_names("vi vo p", remote_launch.SUBSYSTEMS) == (
            ["viz", "voice", "pad"],
            [],
        )

    def test_v_alone_is_ambiguous_on_remote(self, remote_launch):
        _, bad_names = resolve_names("v", remote_launch.SUBSYSTEMS)
        assert bad_names == [("v", ["viz", "voice"])]


LAUNCHERS = [("robot.launch.py", "robot_launch"), ("remote.launch.py", "remote_launch")]


@pytest.mark.parametrize(("file_name", "func_name"), LAUNCHERS)
class TestLauncherSignature:
    def test_param_annotations_are_plain_types(
        self, file_name, func_name, robot_launch, remote_launch
    ):
        # better_launch passes each annotation straight to click.Option(type=...),
        # which cannot build an option from a union such as `str | None`.
        module = robot_launch if file_name == "robot.launch.py" else remote_launch
        func = getattr(module, func_name)
        for param in inspect.signature(func).parameters.values():
            assert isinstance(param.annotation, type), param.name

    def test_defaults_are_literals(self, file_name, func_name):
        # bl reads launch arguments by parsing the source, not by running it,
        # so a default that is a name, not a literal, can't be evaluated.
        tree = ast.parse((LAUNCH_DIR / file_name).read_text())
        func = next(
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name == func_name
        )
        for default in func.args.defaults:
            assert isinstance(default, ast.Constant), ast.dump(default)
