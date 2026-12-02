#!/usr/bin/env python3
# robot.launch.py — top-level dome2 launcher with preset and subsystem selection
# Author: Pito Salas and Claude Code
# Version: 6
# Created: 2026-11-16
# Updated: 2026-12-02
# Open Source Under MIT license
#
# Usage (type the same --preset on the remote computer):
#   bl dome2 robot.launch.py                              # list presets and subsystems
#   bl dome2 robot.launch.py --preset dev                 # drivers + control + vision
#   bl dome2 robot.launch.py --preset pad                 # Yellow Pad, with voice
#   bl dome2 robot.launch.py --preset explore --map_name <name>        # all on robot
#   bl dome2 robot.launch.py --preset explore-split --map_name <name>  # explorer remote
#   bl dome2 robot.launch.py --preset semantic --map_name <name>       # semantic mapping
#   bl dome2 robot.launch.py --preset "explore voice battery" --map_name <name>
#   bl dome2 robot.launch.py --options "d b p"            # à la carte, by prefix
#   bl dome2 robot.launch.py --preset dev --options "b"   # a preset plus extras
#   bl dome2 robot.launch.py --preset dev --is_interactive  # confirm each subsystem
#
# dome_nav's nav mode (AMCL) returns after dome_nav I13; until then:
#   bl dome_nav robot_nav.launch.py
"""dome2's robot-side launcher: include the chosen subsystems' launch files.

`LAUNCH_FILES` maps each subsystem to the package launch file it includes,
plus any fixed per-entry args: `slam`, `nav2`, `explorer` and `announcer` all
come from the one `dome_nav robot.launch.py`, picked by its `unit` argument.
The presets and the selection logic are in `dome2.launch_options` and
`dome2.subsystem_launcher`. `sim_time` and
`map_name` aren't used here: better_launch passes the launcher's arguments to
every included file that declares the same name (`dome_nav`, `dome_semantic`).
"""

from better_launch import launch_this

from dome2.launch_options import LaunchRequest
from dome2.subsystem_launcher import launch_subsystems

# Ordered: this order is the interactive prompt order and the include order.
LAUNCH_FILES = {
    "drivers": ("dome2", "drivers.launch.py"),
    "slam": ("dome_nav", "robot.launch.py", {"unit": "slam"}),
    "nav2": ("dome_nav", "robot.launch.py", {"unit": "nav2"}),
    "explorer": ("dome_nav", "robot.launch.py", {"unit": "explorer"}),
    "announcer": ("dome_nav", "robot.launch.py", {"unit": "announcer"}),
    "control": ("dome_control", "robot.launch.py"),
    "vision": ("dome_vision_ros", "robot.launch.py"),
    "semantic": ("dome_semantic", "robot.launch.py"),
    "voice": ("dome_voice", "robot.launch.py"),
    "foxglove": ("foxglove_bridge", "foxglove_bridge_launch.xml"),
    "battery": ("dome_telemetry", "robot.launch.py"),
    "pad": ("dome_pad", "robot.launch.py"),
}

SUBSYSTEMS = list(LAUNCH_FILES)


@launch_this(ui=True)
def robot_launch(
    preset: str = "",
    options: str = "",
    is_interactive: bool = False,
    sim_time: bool = False,
    map_name: str = "",
):
    """Launch dome2 subsystems by preset, by option prefixes, or both.

    Presets: pad, explore, explore-split, semantic, dev, drivers (activities);
    voice, viz, foxglove, battery (services). Subsystems (any unambiguous
    prefix): drivers, slam, nav2, explorer, announcer, control, vision,
    semantic, voice, foxglove, battery, pad. A wrong or ambiguous name lists
    what is allowed and starts nothing.

    Parameters
    ----------
    preset : str
        Space-separated preset names; this launcher takes each one's robot half.
    options : str
        Space-separated subsystem prefixes, added to the presets' subsystems.
    is_interactive : bool
        Prompt yes/no for each subsystem before launching.
    sim_time : bool
        Passed to the included files that take it (dome_nav).
    map_name : str
        Passed to the included files that take it. slam, explorer and semantic
        need it.
    """
    request = LaunchRequest("robot", preset, options, map_name)
    launch_subsystems(request, is_interactive, LAUNCH_FILES)
