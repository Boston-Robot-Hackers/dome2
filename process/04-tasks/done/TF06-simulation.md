# TF06 Build out the DOME simulation on the remote computer, for Feature F06

**Date Created:** 2026-11-17

## Status

| Step | Title | Status |
|---|---|---|
| TF06.0 | Survey the sim pieces, check the VM, settle the decisions | done (2026-12-10) |
| TF06.1 | Stage 1: robot in a world | done (2026-12-10) |
| TF06.2 | Sim URDF from dome2's model | done (2026-12-10) |
| TF06.3 | Stage 2: SLAM in sim | done (2026-12-10) |
| TF06.4 | Stage 3: Nav2 in sim | done (2026-12-10) |
| TF06.5 | Stage 4: exploration in sim | done (2026-12-10) |
| TF06.6 | Stage 5: dome_viz on the sim, with driving | done (2026-12-10) |
| TF06.7 | Stage 6: station beside the sim | done (2026-12-10) |
| TF06.8 | Retire or fold `dome_nav`'s old sim launch files | done (2026-12-10) |
| TF06.9 | Write the F06 test suite | done (2026-12-10) |
| TF06.10 | End-to-end demo on the VM | done (2026-12-10, by the user: drove the sim from the page) |
| TF06.11 | A harder world: `house` | done (2026-12-10) |
| TF06.12 | One command for the sim, one to start exploring | done (2026-12-10) |

## TF06.0 — Survey the sim pieces, check the VM, settle the decisions

**Description**:

- Read `dome_nav`'s sim launch files, worlds, sim URDFs and sim params.
  Write down what each piece does and what it depends on.
- On the VM, check what is installed: Gazebo version, the `ros_gz`
  packages, and better_launch's `gazebo` module.
- Settle F06's three decisions with the user: the sim URDF, the fate of
  `dome_nav`'s `sim_*.launch.py`, and whether the sim runs `twist_mux` so
  the map page can drive and stop the sim robot.

Record the results in `process/04-tasks/results/TF06-results.md`.

**Already measured there (2026-12-09):** `twist_mux` was tried by hand
against a running sim. The page's drive path works through it, the sim has
no command watchdog, `twist_mux` defaults to `use_sim_time: False`, and the
lidar's sim config is correct.

**Survey done and decisions (a), (b), (c) settled, 2026-12-10** (F06,
*Decisions*). Decision (d), the same day: a separate `sim` argument on
`dome_nav`'s `robot.launch.py` selects the sim params; `sim_time` is not
overloaded. **TF06.0 is done.**

**No code before this step is approved.**

**Test**: none, because this is a survey and decisions.

## TF06.1 — Stage 1: robot in a world

**Description**: Add the first stage of the dome2 sim launch: Gazebo with a
`dome_nav` world, the robot spawned, the bridge,
`robot_state_publisher` and the laser transform, all started directly in
`vm_sim.launch.py` (decision b). Also start the command watchdog: it reads
`/cmd_vel` and republishes to the topic the diff drive listens to (e.g.
`/cmd_vel_base`), zeroing after a timeout. First check whether gz-sim 9's
DiffDrive has a command timeout of its own; if it does, use it instead.

- Add `vm_sim.launch.py` to `stack/launch_conventions.md`'s table (the
  convention test reads it), the README and `stack/launch_inventory.md`.
- Stage 1 used `dome_nav.utils` (`world_spawn_xy`, `write_config`). Import
  it, or take the spawn position another way.

- **Keep the sim off the robot** (F06, *Kept off the robot*).
  `vm_sim.launch.py` refuses to start unless the sim's ROS traffic is
  isolated. Choose the mechanism: a `ROS_DOMAIN_ID` the robot never uses,
  or `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` (both sim and station run on
  the VM). Whichever it is, `station.launch.py` must be started with the
  same setting, and the README says how. Check what the Pi sets first.

Run it on the VM.

**Test**:

- **Static:** a test that the launch's targets exist and that it follows
  F05's convention (better_launch only, literal defaults).
- **Manual on the VM:** `/scan`, `/odom` and `/clock` publish, and the TF
  tree reaches `base_footprint` and the lidar frame.
- **Manual:** with the Pi's base running, `ros2 topic list` on the Pi
  shows none of the sim's topics, and `vm_sim.launch.py` refuses to start
  without the isolation setting.

## TF06.2 — Sim URDF from dome2's model

**Description**: Copy `dome_nav`'s `dome3_sim.urdf` into dome2's
`config/` (decision a). Fix its stale header (it names a nonexistent
`sim_explore.launch.py` and old bridge topics), and point its diff drive at
the watchdog's output topic.

**Test**: a unit test that the sim URDF parses, that its links, joints
and joint origins match `dome3.urdf` less the seven debug-marker links, and
that it has the plugins the bridge needs. It fails when `dome3.durdf`
changes and the sim copy does not.

## TF06.3 — Stage 2: SLAM in sim

**Description**: Include `dome_nav`'s `robot.launch.py` with
`unit="slam"` and `sim=True` (decisions b and d). The `sim` argument is
new in `dome_nav`: it selects the sim params for every unit, and is
separate from `sim_time`. Make sure
`slam_toolbox` reaches `active`, since on Kilted it sometimes does not
(`dome_nav` I13).

**Test**: manual on the VM. `ros2 lifecycle get /slam_toolbox` is `active`,
`/map` publishes, and `map → odom` exists. It is not unit-testable because
it needs Gazebo and SLAM running.

## TF06.4 — Stage 3: Nav2 in sim

**Description**: Include `dome_nav`'s `robot.launch.py` with
`unit="nav2"` and `nav2_params_explore_sim.yaml` (decision b). I13 says
that file was already migrated to Kilted.

- ~~Move the `map → odom` wait into `dome_nav`'s Nav2 unit.~~ Not needed:
  Nav2 came up `active` without it (2026-12-10).
- Nav2 then runs in F42's single-process container, untried in sim.
- Set the sim collision monitor's `cmd_vel_out_topic` to `cmd_vel_nav2`
  (`nav2_params_explore_sim.yaml:448`), as the real params do (decision c).
- Changes in `dome_nav` get their own commit there.

**Test**: manual on the VM. A goal sent with `ros2 action send_goal` moves
the robot, and `bt_navigator` stays up.

## TF06.5 — Stage 4: exploration in sim

**Description**: Add `slam_manager` and `explorer_manager` with the sim
tunings.

- Make the explorer its own boolean argument on `vm_sim.launch.py`, so it
  can be started alone. This replaces `just_explorer.launch.py`.
- Move the tunings out of launch arguments into params YAML files in
  `dome_nav/config/`, picked with one argument (e.g. `--explore_params`).
  Start with the sim values that are now the argument defaults in
  `sim_explore_node.launch.py` and `sim_nav_full.launch.py`.

**Test**:

- **Static:** a test that each explorer params file loads and names only
  parameters the node declares.
- **Manual on the VM:** a goal on the `/explore_area` action makes the
  robot move and the map grow, and its feedback reports progress. (The
  `exploration_start` intent needs dome_mission, which is not in the sim.)

## TF06.6 — Stage 5: dome_viz on the sim, with driving

**Description**: Show the sim in dome_viz with sim time, and make the page's
drive arrows and Stop reach the sim robot.

- `--sim_time` must reach dome_viz. `station.launch.py` passes it and
  `remote.launch.py` declares it, so check it rather than assuming F05 left
  it undone.
- Start `twist_mux` in `vm_sim.launch.py` with dome2's
  `config/twist_mux.yaml` (decision c). The sim cannot include
  `drivers.launch.py`, so the five-line block is repeated.
- `twist_mux` is installed on the VM as of 2026-12-09 (apt, 4.5.0), but by
  hand, not by any launch file.
- Start it with `use_sim_time: True`: plainly started it reads the wall clock
  while its input timeouts are 0.5 s (TF06-results.md).
- The command watchdog (TF06.1) is what stops a runaway: Gazebo's diff
  drive latches the last command (measured 2026-12-09).

**Test**:

- **Static:** a test that `sim_time` reaches dome_viz `remote.launch.py`'s arguments.
- **Manual:** the page shows the sim map and robot; the arrows drive it;
  Stop halts it and Release lets it drive again.
- **Manual:** `make check-cmd-vel` against the sim — it checks that `twist_mux` alone publishes `/cmd_vel`.

## TF06.7 — Stage 6: station beside the sim

**Description**: Run `bl dome2 station.launch.py --sim_time True` beside
the sim, with all three parts on. Check that `--sim_time` reaches the LLM
node and `pad_buttons` as it does dome_viz, and fix it if not. Write the
two-terminal start into the README's sim section.

**Test**:

- **Static:** a test that `station.launch.py` passes `sim_time` to each
  file it includes that declares it.
- **Manual on the VM:** a question on `/voice/llm_text` gets an answer on
  `/voice/llm_reply`; `pad_buttons` is up (it gets no `/joy`: the pad is out
  of scope).

## TF06.8 — Retire or fold `dome_nav`'s old sim launch files

**Description**: Delete `sim_robot`, `sim_slam`, `sim_nav2`,
`sim_explore_node`, `sim_nav_full` and `sim_rviz` (decision b), and
`dome_nav`'s `dome3_sim.urdf` and `minimal_sim.urdf`, once nothing uses
them. Remove the `sim_*` entry from `KNOWN_EXCEPTIONS` in
`test/test_launch_conventions.py` and from `stack/launch_conventions.md`.
Update `stack/launch_inventory.md` and `dome_nav`'s *Sim troubleshooting*
notes. Changes in `dome_nav` get their own commit there.

**Test**: F05's convention test (TF05.6). No launch file or doc may
reference a sim file that no longer exists.

## TF06.9 — Write the F06 test suite

**Description**: Collect and finish F06's automated tests in dome2:

- the sim launch's static checks (targets exist, convention)
- the URDF parity test
- the watchdog's timeout, if it is a dome2 node
- the `sim_time` pass-through test

Run them with `/usr/bin/python3 -m pytest`.

**Test**: this task is the test suite.

## TF06.10 — End-to-end demo on the VM

**Description**: Run F06's demo by hand, from one command to exploration
shown in dome_viz. Record the commands and results in the feature file.

**Test**: manual only. It needs Gazebo and a browser.

## TF06.11 — A harder world: `house`

**Description**: Added 2026-12-10 at the user's request. A 15 x 15 m house
in `dome_nav/worlds/house.world`, floor plan approved by the user:

- seven rooms off a 1.2 m hallway; two loops
- clutter: chairs and tables as legs below the lidar plane, solid beds,
  sofa, island, shelves and boxes
- hard spots: the long hallway, a dead-end bath, a 0.7 m office door, a
  0.8 m aisle between boxes in the store room

Static boxes and cylinders only, no downloaded models. Spawn in the hallway
(`WORLD_SPAWN_XY` in `dome_nav/utils.py`). Run with `--world_name house`.

**Test**:

- **Static:** the world parses (`gz sdf -k`) and has a spawn point.
- **Manual on the VM:** exploration maps the house; record the time, the
  real-time factor and the load.

## TF06.12 — One command for the sim, one to start exploring

**Description**: Asked for by the user (2026-12-10). `make sim` runs the
whole VM-side sim in one terminal: `vm_sim.launch.py` on domain 42, which
now includes station on sim time (`station: bool = True`). `WORLD` (default
`house`), `MAP` (default the world's name) and `GUI=1`. `make sim-explore`
sends the `/explore_area` goal on domain 42, refusing if the sim isn't up.
Both set the domain themselves. One launch, not two `bl` processes, so
Ctrl-C stops everything. The agreed exception to F18's proposed "make
doesn't start nodes".

**Test**: `test_vm_sim_launch.py`: station included by default, left out
with `--station False`. `test_makefile_forwarding.py`, by dry run: `sim`
runs vm_sim on domain 42 with the world, map and GUI passed, the map
defaulting to the world; `sim-explore` sends the goal on domain 42. Then
one run on the VM.

