#!/usr/bin/env python3
# station.launch.py — the remote computer: map view, LLM node, pad buttons
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-05
# Updated: 2026-12-10
# Open Source Under MIT license
#
# Usage:
#   bl dome2 station.launch.py
#   bl dome2 station.launch.py --llm False --pad False            # the map view alone
#   bl dome2 station.launch.py --explorer True --map_name kitchen # explorer off the robot
"""Start the remote computer's side of the stack.

The map view is started with its drive arrows, so anyone who can open the
page can move the robot; for view only, run `bl dome_viz remote.launch.py`.
The pad's Joke key needs the LLM node. `sim_time` and `map_name` are
passed to the includes explicitly, not left to better_launch's pass-through
by name: that passes the *top-level* file's arguments, which are not
station's when vm_sim.launch.py includes it.
"""

from better_launch import BetterLaunch, launch_this

from dome2.launch_refusal import refuse


@launch_this(ui=True)
def station_launch(
    viz: bool = True,
    llm: bool = True,
    pad: bool = True,
    explorer: bool = False,
    map_name: str = "",
    sim_time: bool = False,
):
    """Start the map view, the LLM node and the pad buttons.

    Parameters
    ----------
    viz : bool
        The live map view on port 8080, with drive arrows.
    llm : bool
        dome_voice's LLM node (Whisper and Claude).
    pad : bool
        The Yellow Pad's button node.
    explorer : bool
        Also start dome_nav's explorer here; start explore.launch.py on the
        robot with --explorer False. Needs --map_name.
    map_name : str
        The map the explorer records. Required with --explorer True.
    sim_time : bool
        Use simulated time (/clock): with vm_sim.launch.py, where the page
        drives the sim robot. A bag replay uses dome_viz's `make replay`.
    """
    bl = BetterLaunch()
    if explorer and not map_name:
        refuse(bl, "station.launch.py --explorer True needs --map_name <name>.")
        return
    if viz:
        bl.include("dome_viz", "remote.launch.py", teleop=True, sim_time=sim_time)
    if llm:
        bl.include("dome_voice", "remote.launch.py")
    if pad:
        bl.include("dome_pad", "remote.launch.py")
    if explorer:
        bl.include(
            "dome_nav",
            "remote.launch.py",
            unit="explorer",
            map_name=map_name,
            sim_time=sim_time,
        )
