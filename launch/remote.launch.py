#!/usr/bin/env python3
# remote.launch.py — dome2 launcher for the remote computer's side of the stack
# Author: Pito Salas and Claude Code
# Version: 8
# Created: 2026-11-16
# Updated: 2026-12-03
# Open Source Under MIT license
#
# Examples (type the same --preset as on the robot):
#   bl dome2 remote.launch.py                        # list presets and subsystems
#   bl dome2 remote.launch.py --preset viz           # dome_viz map view, with drive arrows
#   bl dome2 remote.launch.py --preset voice         # dome_voice LLM node (Whisper + Claude)
#   bl dome2 remote.launch.py --preset "voice viz"   # both
#   bl dome2 remote.launch.py --preset pad           # LLM node + Yellow Pad (rosbridge, buttons)
#   bl dome2 remote.launch.py --preset explore-split --map_name <name>  # explorer, off-robot
#   bl dome2 remote.launch.py --preset "explore-split voice viz" --map_name <name>
#   bl dome2 remote.launch.py --options "vi" --sim_time True  # à la carte, by prefix
#   bl dome2 remote.launch.py --preset viz --is_interactive   # confirm each subsystem
"""Remote-computer counterpart of `robot.launch.py`, with the same interface.

Subsystems that run off the robot are listed here: dome_viz's map view,
dome_voice's LLM node (F14), dome_pad's rosbridge and button node (F09), and
dome_nav's remote-capable `slam` and `explorer`, which also appear in
`robot.launch.py`: a preset fixes the side, and with `--options` the operator
picks it (stack launch conventions, *Placement*). `v` alone is ambiguous
between viz and voice; use `vi` or `vo`. `viz` turns on the page's drive
arrows, so anyone who can open the page can move the robot; for view only, run
`bl dome_viz remote.launch.py`. `voice` needs `ANTHROPIC_API_KEY`. `sim_time` and `map_name` aren't used here: better_launch
passes them to every included file that declares them.
"""

from better_launch import launch_this

from dome2.launch_options import LaunchRequest
from dome2.subsystem_launcher import launch_subsystems

# Ordered: this order is the interactive prompt order and the include order.
LAUNCH_FILES = {
    "viz": ("dome_viz", "remote.launch.py", {"teleop": True}),
    "voice": ("dome_voice", "remote.launch.py"),
    "pad": ("dome_pad", "remote.launch.py"),
    "slam": ("dome_nav", "remote.launch.py", {"unit": "slam"}),
    "explorer": ("dome_nav", "remote.launch.py", {"unit": "explorer"}),
}

SUBSYSTEMS = list(LAUNCH_FILES)


@launch_this(ui=True)
def remote_launch(
    preset: str = "",
    options: str = "",
    is_interactive: bool = False,
    sim_time: bool = False,
    map_name: str = "",
):
    """Launch remote-side subsystems by preset, by option prefixes, or both.

    Presets: the same names as on the robot; this launcher takes each one's
    remote half (pad, explore-split, voice and viz have one). Subsystems (any
    unambiguous prefix): viz (dome_viz live map view), voice (dome_voice LLM
    node: Whisper and Claude), pad (rosbridge for the Yellow Pad's ROS tab,
    and pad_buttons), slam and explorer (dome_nav, also offered on the robot).
    A wrong or ambiguous name lists what is allowed and starts nothing.

    Parameters
    ----------
    preset : str
        Space-separated preset names; this launcher takes each one's remote half.
    options : str
        Space-separated subsystem prefixes, added to the presets' subsystems.
    is_interactive : bool
        Prompt yes/no for each subsystem before launching.
    sim_time : bool
        Passed to the included files that take it (viz, dome_nav).
    map_name : str
        Passed to the included files that take it. slam and explorer need it.
    """
    request = LaunchRequest("remote", preset, options, map_name)
    launch_subsystems(request, is_interactive, LAUNCH_FILES)
