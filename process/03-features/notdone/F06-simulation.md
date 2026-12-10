# Feature description for feature F06

Feature file name must be `FNN-<slug>.md` where `NN` matches the feature number.

# F06 — Build out the DOME simulation on the remote computer

**Priority**: Medium

**Date Created:** 2026-11-17

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Get a simulation of the DOME stack running on the remote
computer (the VM), started from one dome2 launch.

### Why

`dome_nav` has sim pieces from earlier work:

- five launch files (`sim_robot`, `sim_slam`, `sim_nav2`,
  `sim_explore_node`, `sim_nav_full`) plus `sim_rviz`
- two Gazebo worlds (`multi_room`, `simple_room`)
- sim URDF copies (`dome3_sim.urdf`, `minimal_sim.urdf`)
- sim SLAM and Nav2 params
- `02-doc/simhowto.md`

**They have never been tested end to end** (user, 2026-11-17). A working
sim lets stack changes be tried without the robot, on the computer with CPU
to spare.

### Where it lives

The sim spans several packages, so it is a *global* configuration (spec:
"Global vs package launch files").

- **Its top-level launch lives in dome2.**
- **`dome_nav` keeps its nav-specific pieces**: worlds, sim SLAM and Nav2
  params, the explorer.
- **The robot model comes from dome2**, the owner of the real URDF
  (`config/dome3.durdf` → `dome3.urdf`), not from `dome_nav`'s copies.

### Built in stages

Each stage is shown to work on the VM before the next one starts:

1. **Robot in a world**: Gazebo, the robot spawned, the bridge, and
   `/scan`, `/odom`, `/clock` and TF publishing.
2. **SLAM**: `/map` and `map → odom`, with `slam_toolbox` reaching `active`.
3. **Nav2**: a goal sent in sim moves the robot.
4. **Exploration**: an `exploration_start` intent grows the map. The
   explorer is its own stage, so `--options` can start it alone (this
   replaces `dome_nav`'s `just_explorer.launch.py`). Its tunings live in
   params YAML files in `dome_nav/config/`, chosen with one argument such as
   `--explore_params <file>`. Comparing two tunings means running with two
   files.
5. **Viewing and driving**: dome_viz shows the sim map, using sim time,
   and the page's drive arrows and Stop move and halt the sim robot through
   the same `/cmd_vel_<source>` topics and `twist_mux` gate as the real
   robot (F14).

### Out of scope

- Mission (`dome_mission`) in sim.
- Perception (camera, `dome_vision`) in sim.
- Voice.
- Tuning the sim to match the real robot's behaviour.

The first three are **F17**'s scope, taken up once F06's five stages work.

### Decisions to settle first (TF06.0)

- **Launch shape.** A dome2 `sim.launch.py` with the same `--options`
  interface, with stages as subsystems? Or a `sim` subsystem of
  `remote.launch.py`?
- **Sim URDF.** Generate it from dome2's `dome3.durdf`, adding the Gazebo
  plugins (diff drive, lidar)? Or adopt one of `dome_nav`'s copies for now?
- **What happens to `dome_nav`'s `sim_*.launch.py`.** Fold them into the
  dome2 launch, or keep them as package-level pieces it includes? F05's
  two-level rule decides.
- **Whether the sim runs `twist_mux`.** Checked on the VM, 2026-12-09:
  the map page publishes `/cmd_vel_page` and `/cmd_vel_stop` with **no
  subscriber at all**. `twist_mux` is started by `drivers.launch.py`, which
  is robot-only, and in sim Nav2's collision monitor writes straight to
  `/cmd_vel` (`nav2_params_explore_sim.yaml`, `cmd_vel_out_topic`), which
  the Gazebo bridge carries to the robot. So the page cannot drive or stop
  the sim robot, and the single gate F14 guarantees on the robot is simply
  absent in sim.

  Run `twist_mux` with dome2's `config/twist_mux.yaml` and move the sim
  collision monitor's output to `cmd_vel_nav2`, so sim and robot share one
  velocity path? Or accept a view-only page in sim and say so? Note
  `twist_mux` 4.5.0 was installed on the VM on
  2026-12-09 (apt) but is started by no launch file; `topic_tools` is still
  not installed.

## How to Demo

**Setup**: the VM, with the workspace pulled and built. Gazebo must be
installed (whether it is has not been checked). Set
`LIBGL_ALWAYS_SOFTWARE=1` (`simhowto.md`).

**Steps**:
1. Start the sim from dome2 with all stages, e.g.
   `bl dome2 sim.launch.py --options "w s n e v"`. The exact command is
   settled in TF06.0.
2. Check that `/scan`, `/odom`, `/clock` and `/map` are publishing.
3. Publish an `exploration_start` intent on `/intent`.
4. Open dome_viz in a browser.
5. Drive the robot with the page's arrows, then press Stop and Release.

**Expected output**: Gazebo shows the robot in `multi_room`. dome_viz shows
the map growing as the robot explores. The arrows move the robot and Stop
halts it, as on the robot. Stopping the launch exits cleanly.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
