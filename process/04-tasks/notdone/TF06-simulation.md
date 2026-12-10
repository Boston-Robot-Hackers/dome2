# TF06 Build out the DOME simulation on the remote computer, for Feature F06

**Date Created:** 2026-11-17

## Status

| Step | Title | Status |
|---|---|---|
| TF06.0 | Survey the sim pieces, check the VM, settle the decisions | not done |
| TF06.1 | Stage 1: robot in a world | not done |
| TF06.2 | Sim URDF from dome2's model | not done |
| TF06.3 | Stage 2: SLAM in sim | not done |
| TF06.4 | Stage 3: Nav2 in sim | not done |
| TF06.5 | Stage 4: exploration in sim | not done |
| TF06.6 | Stage 5: dome_viz on the sim, with driving | not done |
| TF06.7 | Retire or fold `dome_nav`'s old sim launch files | not done |
| TF06.8 | Write the F06 test suite | not done |
| TF06.9 | End-to-end demo on the VM | not done |

## TF06.0 — Survey the sim pieces, check the VM, settle the decisions

**Description**:

- Read `dome_nav`'s sim launch files, worlds, sim URDFs, sim params and
  `simhowto.md`. Write down what each piece does and what it depends on.
- On the VM, check what is installed: Gazebo version, the `ros_gz`
  packages, and better_launch's `gazebo` module.
- Settle F06's four decisions with the user: the launch shape, the sim
  URDF, the fate of `dome_nav`'s `sim_*.launch.py`, and whether the sim
  runs `twist_mux` so the map page can drive and stop the sim robot.

Record the results in `process/04-tasks/results/TF06-results.md`.

**Already measured there (2026-12-09):** `twist_mux` was tried by hand
against a running sim. The page's drive path works through it, the sim has
no command watchdog, `twist_mux` defaults to `use_sim_time: False`, and the
lidar's sim config is correct. The `twist_mux` decision now has evidence;
the choice itself is still the user's.

**No code before this step is approved.**

**Test**: none, because this is a survey and decisions.

## TF06.1 — Stage 1: robot in a world

**Description**: Add the first stage of the dome2 sim launch: Gazebo with a
`dome_nav` world, the robot spawned, the bridge, and
`robot_state_publisher`. Run it on the VM.

**Test**:

- **Static:** a test that the launch's targets exist and that it follows
  F05's convention (better_launch only, literal defaults).
- **Manual on the VM:** `/scan`, `/odom` and `/clock` publish, and the TF
  tree reaches `base_footprint` and the lidar frame.

## TF06.2 — Sim URDF from dome2's model

**Description**: Make the sim use dome2's robot model, as decided in
TF06.0. Either generate a sim variant from `config/dome3.durdf` with the
Gazebo plugins added, or adopt a `dome_nav` copy as an interim step.

**Test**: a unit test that the sim URDF parses and has the same link and
frame names as `dome3.urdf`, plus the plugins the bridge needs.

## TF06.3 — Stage 2: SLAM in sim

**Description**: Add SLAM with `dome_nav`'s sim params. Make sure
`slam_toolbox` reaches `active`, since on Kilted it sometimes does not
(`dome_nav` I13).

**Test**: manual on the VM. `ros2 lifecycle get /slam_toolbox` is `active`,
`/map` publishes, and `map → odom` exists. It is not unit-testable because
it needs Gazebo and SLAM running.

## TF06.4 — Stage 3: Nav2 in sim

**Description**: Add Nav2 with `nav2_params_explore_sim.yaml`. I13 says
that file was already migrated to Kilted. Check that `/cmd_vel` has one type
in sim.

**Test**: manual on the VM. A goal sent with `ros2 action send_goal` moves
the robot, and `bt_navigator` stays up.

## TF06.5 — Stage 4: exploration in sim

**Description**: Add `slam_manager` and `explorer_manager` with the sim
tunings.

- Make the explorer its own stage, so `--options` can start it alone. This
  replaces `just_explorer.launch.py`.
- Move the tunings out of launch arguments into params YAML files in
  `dome_nav/config/`, picked with one argument (e.g. `--explore_params`).
  Start with the sim values that `simhowto.md` passes by hand.

**Test**:

- **Static:** a test that each explorer params file loads and names only
  parameters the node declares.
- **Manual on the VM:** an `exploration_start` intent on `/intent` makes
  the robot move and the map grow, and `/explore/status` reports progress.

## TF06.6 — Stage 5: dome_viz on the sim, with driving

**Description**: Show the sim in dome_viz with sim time, and make the page's
drive arrows and Stop reach the sim robot.

- `--sim_time` must reach dome_viz. `station.launch.py` passes it and
  `remote.launch.py` declares it, so check it rather than assuming F05 left
  it undone.
- Apply TF06.0's `twist_mux` decision. If the sim runs `twist_mux`, start it
  with dome2's `config/twist_mux.yaml` and move the sim collision monitor's
  output to `cmd_vel_nav2`, so `/cmd_vel` has exactly one publisher in sim
  as on the robot. If not, say in the README that the sim page is view-only.
- `twist_mux` is installed on the VM as of 2026-12-09 (apt, 4.5.0), but by
  hand, not by any launch file.
- Start it with `use_sim_time: True`: plainly started it reads the wall clock
  while its input timeouts are 0.5 s (TF06-results.md).
- **Give the sim a command watchdog.** Gazebo's diff drive latches the last
  command, so a publisher that stops leaves the sim robot driving forever —
  measured on 2026-12-09. The robot's base firmware expires commands; the sim
  must too, or every dropped publisher is a runaway.

**Test**:

- **Static:** a test that `sim_time` reaches dome_viz `remote.launch.py`'s arguments.
- **Manual:** the page shows the sim map and robot; the arrows drive it;
  Stop halts it and Release lets it drive again.
- **Manual:** `make check-cmd-vel` against the sim, if the sim runs
  `twist_mux` — it checks that `twist_mux` alone publishes `/cmd_vel`.

## TF06.7 — Retire or fold `dome_nav`'s old sim launch files

**Description**: Apply TF06.0's decision to `sim_robot`, `sim_slam`,
`sim_nav2`, `sim_explore_node`, `sim_nav_full` and `sim_rviz`. Update
`dome_nav`'s `simhowto.md` and `stack/launch_inventory.md`. Changes in
`dome_nav` get their own commit there.

**Test**: F05's convention test (TF05.6). No launch file or doc may
reference a sim file that no longer exists.

## TF06.8 — Write the F06 test suite

**Description**: Collect and finish F06's automated tests in dome2:

- the sim launch's static checks (targets exist, convention)
- the URDF test
- the `sim_time` pass-through test

Run them with `/usr/bin/python3 -m pytest`.

**Test**: this task is the test suite.

## TF06.9 — End-to-end demo on the VM

**Description**: Run F06's demo by hand, from one command to exploration
shown in dome_viz. Record the commands and results in the feature file.

**Test**: manual only. It needs Gazebo and a browser.
