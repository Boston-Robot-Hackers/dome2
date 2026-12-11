# Feature description for feature F06

Feature file name must be `FNN-<slug>.md` where `NN` matches the feature number.

# F06 — Build out the DOME simulation on the remote computer

**Priority**: Medium

**Date Created:** 2026-11-17

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: Get a simulation of the DOME stack running on the remote
computer (the VM), started from one dome2 launch.

### Why

`dome_nav` has sim pieces from earlier work:

- five launch files (`sim_robot`, `sim_slam`, `sim_nav2`,
  `sim_explore_node`, `sim_nav_full`) plus `sim_rviz`
- three Gazebo worlds (`multi_room`, `simple_room`, `narrow_door`)
- sim URDF copies (`dome3_sim.urdf`, `minimal_sim.urdf`)
- sim SLAM and Nav2 params
- `simhowto.md`, deleted 2026-11-28; what survives is in `dome_nav`'s
  `process/02-doc/notes.md`, *Sim troubleshooting*

**They have never been tested end to end** (user, 2026-11-17). A working
sim lets stack changes be tried without the robot, on the computer with CPU
to spare.

### Where it lives

The sim spans several packages, so it is a *global* configuration (spec:
"Global vs package launch files").

- **Its top-level launch lives in dome2: `launch/vm_sim.launch.py`**
  (user, 2026-12-10). It follows the F13 convention
  (`stack/launch_conventions.md`): a plain list of `bl.include` calls with
  `if` on boolean arguments, one per stage after the first.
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
4. **Exploration**: a goal on the `/explore_area` action grows the map
   (dome_mission turns `exploration_start` into that goal; mission is not in
   the sim). The
   explorer is its own boolean argument, so it can be started alone (this
   replaces `dome_nav`'s `just_explorer.launch.py`). Its tunings live in
   params YAML files in `dome_nav/config/`, chosen with one argument such as
   `--explore_params <file>`. Comparing two tunings means running with two
   files.
5. **Viewing and driving**: dome_viz shows the sim map, using sim time,
   and the page's drive arrows and Stop move and halt the sim robot through
   the same `/cmd_vel_<source>` topics and `twist_mux` gate as the real
   robot (F14). The page is started by `station.launch.py --sim_time True`,
   beside the sim, not by `vm_sim.launch.py`.
6. **Station beside the sim** (user, 2026-12-10): `station.launch.py
   --sim_time True` with all its parts — the map page, `dome_voice`'s LLM
   node and `pad_buttons`. No new launch code: station already runs on the
   VM and takes `--sim_time`. In sim the LLM's replies are only a topic
   (`/voice/llm_reply`; no speech), and its intents act on nothing: the
   nodes that take `/intent` (mission, control) are not in the sim.

### Built and run (2026-12-10)

Stages 1–6 ran on the VM; results in `process/04-tasks/results/TF06-results.md`.
Two things learned on the way:

- **Gazebo runs headless by default.** Its GUI, rendered in software, took
  over 4 of 8 cores and starved Nav2 until its heartbeat failed.
  `--gui True` shows the window.
- **Nav2's `docking_server` is a second, idle `/cmd_vel` publisher.**
  Upstream `navigation_launch.py` loads it with no way to leave it out, and
  dome_nav keeps upstream's launch rather than a copy (user, 2026-12-10).
  `make check-cmd-vel` allows it.

### Kept off the robot

**A sim run must not reach the robot.** Nothing separates the sim's ROS
traffic from the robot's today: `ROS_DOMAIN_ID` is unset on the VM, and
nothing in `~/rosutils` or `notes.md` sets it. With the Pi's base running,
the sim's `twist_mux` would publish `/cmd_vel` where the robot's base
listens, and `/scan`, `/odom` and TF would mix. `vm_sim.launch.py` refuses
to start unless the sim is isolated; how is settled in TF06.1. Remembering
`make base-stop` is not enough.

### Out of scope

- The camera in sim: **F17**, taken up once F06's stages work.
- **Driving with the Yellow Pad.** The pad's rosbridge host is compiled
  into its firmware (`ROSBRIDGE_HOST`, the Pi), and the user will not
  reflash it for sim runs (2026-12-10). Untried option, if wanted later:
  with base stopped, forward the Pi's port 9090 to the VM
  (`socat TCP-LISTEN:9090,fork TCP:<VM IP>:9090`). `pad_buttons` still runs
  (stage 6); it only gets no `/joy`.
- Mission, object detection, the semantic map, voice and battery telemetry.
  None of them is planned for the sim (user, 2026-12-10).
- Tuning the sim to match the real robot's behaviour.

### Decisions (settled 2026-12-10, TF06.0)

The user accepted the architect's three recommendations. The reasoning is in
`process/04-tasks/results/TF06-results.md`, TF06.0.

- **(a) Sim URDF: dome2 keeps a sim copy.** `dome_nav`'s `dome3_sim.urdf`
  moves into dome2's `config/`, with a test that its links, joints and
  origins match `dome3.urdf` (less the seven debug-marker links). Generating
  it from `dome3.durdf` is deferred: the generator is not on the VM, and
  `dome3.urdf` has no inertia. `minimal_sim.urdf` is a different robot
  (0.30 m wheel separation) and is not used.
- **(b) The old sim launches are split, then deleted.** Gazebo, the spawn,
  the bridge, `robot_state_publisher` and the laser transform are the sim's
  drivers, started directly in `vm_sim.launch.py`, as `drivers.launch.py`
  starts `twist_mux`. slam, Nav2 and the explorer come from `dome_nav`'s
  `robot.launch.py` units (the sim stands in for the robot), with sim
  params. (The planned wait for `map → odom` before Nav2 was not needed:
  Nav2 came up `active` without it, 2026-12-10.) All six `sim_*` files are deleted last (TF06.8).
- **(c) The sim runs `twist_mux`.** The sim collision monitor's output moves
  to `cmd_vel_nav2`, as the real params already do, so `/cmd_vel` has one
  publisher in sim as on the robot.
- **The watchdog sits downstream of `/cmd_vel`**, as the robot's firmware
  does: a dome2 node reads `/cmd_vel` and republishes to a base topic (e.g.
  `/cmd_vel_base`) that the diff drive listens to. A publisher on
  `/cmd_vel` itself would break (c). If gz-sim 9's DiffDrive has a command
  timeout of its own (unverified), it replaces the node.

- **(d) A separate `sim` argument selects the sim params** (user,
  2026-12-10). `dome_nav`'s `robot.launch.py` gains `sim: bool = False`;
  `sim_time` keeps meaning only the clock, so a bag replay with
  `--sim_time True` still gets the real params. `vm_sim.launch.py` passes
  both.

## How to Demo

**Setup**: the VM, with the workspace pulled and built. Gazebo Sim 9.7.0
and `ros_gz` 2.1.19 are installed (checked 2026-12-10). Set
`LIBGL_ALWAYS_SOFTWARE=1`.

**Steps**:
1. Start the sim from dome2 with all stages, e.g.
   `bl dome2 vm_sim.launch.py --map_name sim1`. The argument names are
   settled in TF06.1.
2. In a second terminal: `bl dome2 station.launch.py --sim_time True`.
3. Check that `/scan`, `/odom`, `/clock` and `/map` are publishing.
4. Start exploring: `ros2 action send_goal --feedback /explore_area
   dome_nav_msgs/action/ExploreArea "{map_name: ''}"`.
5. Open dome_viz in a browser.
6. Drive the robot with the page's arrows, then press Stop and Release.
7. Publish a question on `/voice/llm_text`; an answer appears on
   `/voice/llm_reply`.

**Expected output**: Gazebo shows the robot in `multi_room`. dome_viz shows
the map growing as the robot explores. The arrows move the robot and Stop
halts it, as on the robot. The LLM node answers. Nothing reaches the
robot. Stopping both launches exits cleanly.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
