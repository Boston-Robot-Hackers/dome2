# TF06 results

Run results and measurements for `TF06-simulation.md`, by step.

## TF06.0 — Survey the sim pieces, check the VM, settle the decisions

**`twist_mux` tried by hand against a running sim (2026-12-09).** The sim
was `sim_nav_full.launch.py` (`multi_room`) plus `station.launch.py`, both
already up; `twist_mux` 4.5.0 was installed from apt and started by hand
with dome2's `config/twist_mux.yaml`, `cmd_vel_out` remapped to `/cmd_vel`.
Nav2 kept its own path to `/cmd_vel`, by the user's choice, so the gate was
only ever over the page's inputs.

- **The page's drive path works through the mux.** Before it, `/cmd_vel_page`
  and `/cmd_vel_stop` had **no subscriber at all**; after it, `/cmd_vel_page`
  relayed to `/cmd_vel` at about 10 Hz and the sim robot drove at exactly the
  commanded 0.15 m/s. So nothing is missing from `dome_viz` or the page —
  the sim simply has no `twist_mux`, because `drivers.launch.py` is robot-only.

- **A lost publisher is a runaway robot in sim.** When every mux input timed
  out, `twist_mux` went silent, and Gazebo's diff drive **latched the last
  command**: the robot kept driving at 0.15 m/s indefinitely. It took an
  explicit zero on `/cmd_vel_page` to stop it. By then it had run into a wall
  and wheel odom had slipped 5.3 m from the slam pose (odom x 14.0 against
  `map → base_footprint` 8.7).

  On the robot the base firmware has its own watchdog, so this failure cannot
  happen there. **The sim needs an equivalent** — a watchdog, or the diff
  drive plugin configured to expire a command — or any dropped publisher
  leaves the sim robot driving. This is a stage-5 requirement, not a detail.

- **`twist_mux` defaults to `use_sim_time: False`.** Started plainly it reads
  the wall clock, while its input timeouts are 0.5 s. Wired into the sim
  launch it needs `use_sim_time: True`.

- **The lidar's sim config is correct**, so "no laser beams" is a viewing
  question, not a model one: `<visualize>true</visualize>` is set in both
  `dome3_sim.urdf:293` and `minimal_sim.urdf:226`, and `sim_robot.launch.py:31`
  spawns `minimal_sim.urdf` by default. `/scan` ran at 10.5 Hz with real
  data (closest return 0.185 m against the wall). How to toggle ray drawing
  in this Gazebo version is **unverified**.

- **`dome_viz` needs `--sim_time True` in sim.** Its bridge makes every scan
  wait for its transform (`bridge_node.py:27`; scans are stamped about 45 ms
  ahead), which cannot succeed on the wall clock against a `/clock` sim,
  while the latched map still draws. Suspected cause of a map page with no
  scan on it; **not yet confirmed** by a run with the flag on.

**Sim health while all this ran:** `/scan` 10.5 Hz, `/odom` 20.1 Hz,
`/clock` 567 Hz, `/map` 2.0 Hz, and `slam_toolbox`, `bt_navigator`,
`controller_server` and `collision_monitor` all `active [3]`.

**Two VM gotchas that cost time:**

- **The `ros2` daemon lies here.** `ros2 lifecycle get` and `ros2 param get`
  answered `Node not found` for live nodes; the same calls with
  `--no-daemon --spin-time 8` returned `active [3]`. `ros2 daemon stop`
  first, as `dome_nav`'s `notes.md` already says for `ros2 node list`.
- **Killing the launches leaves `gz sim` running.** `gz sim server` and
  `gz sim gui` survived, which is the orphan-process collision `dome_nav`'s
  `notes.md` warns about. Check `pgrep -af "gz sim"` before restarting.

### Survey: dome_nav's sim pieces (2026-12-10)

All paths are under `/home/pitosalas/ros2_ws/src/dome_nav/`. All six
launch files use better_launch (`@launch_this(ui=True)`); none imports
`launch` or `launch_ros`. They are listed in
`test/test_launch_conventions.py:72` as `KNOWN_EXCEPTIONS`
(`("dome_nav", "sim_*.launch.py")`), so the convention test skips them.

**`launch/sim_robot.launch.py`** (114 lines)

- Starts Gazebo with `gazebo.gazebo_launch("dome_nav", f"{world_name}.world", gz_args=["-r"])`,
  spawns the model, starts `GazeboBridge`s, `robot_state_publisher` and a
  static transform `laser` to `dome2/base_footprint/lidar`.
- Arguments: `world_name` (required, empty default raises through
  `require_world_name`), `urdf_name` (default `minimal_sim.urdf`).
- Bridges: `/clock`, `/scan`, `/odom` (gz type overridden to
  `gz.msgs.Odometry`), `/tf` (gz to ros), `/cmd_vel` (ros to gz),
  `/model/dome2/joint_state`. Lines 57-73.
- Depends on `dome_nav.utils` (`require_world_name`, `world_spawn_xy`,
  `write_config`) and `ros_gz_sim` (through better_launch's gazebo module).
- Under the two-level rule: it is a nav package launching Gazebo and the
  robot model, which are not nav pieces. Its contents would have to move
  to dome2 (it is the natural stage 1 of `vm_sim.launch.py`) or stay in
  dome_nav behind a `remote.launch.py` unit.

**`launch/sim_slam.launch.py`** (23 lines)

- One `bl.include("slam_toolbox", "online_async_launch.py", ...)` with
  `config/mapper_params_online_async_sim.yaml` and `use_sim_time: "true"`.
- Does not start `slam_manager`, and does not make sure `slam_toolbox`
  reaches `active`.
- Overlaps `dome_nav.launch_units.start_slam` (`dome_nav/launch_units.py`),
  which does the same with `sim_time` and the real-robot params file
  (`SLAM_CONFIG = "mapper_params_online_async.yaml"`) and adds
  `slam_manager`. The only difference for sim is the params file name.

**`launch/sim_nav2.launch.py`** (24 lines)

- One include of `nav2_bringup` `navigation_launch.py` with
  `config/nav2_params_explore_sim.yaml`, `use_sim_time: "true"`. No
  composition container.
- Overlaps `launch_units.start_nav2`, which uses a container
  (`nav2_container`, F42) and `nav2_params_explore_real.yaml`.
- The sim params file loads whole; its `collision_monitor` writes
  `cmd_vel_out_topic: cmd_vel` (`config/nav2_params_explore_sim.yaml:448`),
  which is where the twist_mux decision comes from.

**`launch/sim_explore_node.launch.py`** (75 lines)

- Starts `explorer_manager_node` with 14 tuning arguments in the signature
  (literal defaults, required by better_launch) and `use_sim_time: True`.
- Overlaps `launch_units.start_explorer`, which takes `EXPLORER_PARAMS`
  (the real-robot values; several differ from the sim defaults, e.g.
  `max_frontier_dist` 15.0 here against 0.0, `min_frontier_dist` 0.9
  against 0.5, `use_path_distance` False against True).
- F06 stage 4 already plans to replace the 14 arguments with a params YAML.

**`launch/sim_nav_full.launch.py`** (132 lines)

- Composes the above: `sim_robot`, `sim_slam`, `wait_for_map_odom_tf()`
  (polls `map` to `odom` for up to 30 s with a TF listener on
  `bl.shared_node`), `sim_nav2`, `sim_explore_node`, then `slam_manager_node`.
- It **includes other dome_nav files, which is fine inside one package, but
  it is the sim's whole top level**, so under the convention that role moves
  to dome2.
- The wait between SLAM and Nav2 exists because Nav2's `global_costmap`
  waits only 0.5 s for `map` to `odom` and `lifecycle_manager` then aborts
  the bringup (the file's own comment, lines 12-14 and 37-41). A plain
  `bl.include` list has no such wait; stage 3 of F06 needs to deal with it.
- Calls `setproctitle("sim_nav_full")` to keep the ROS log file name under
  255 characters.

**`launch/sim_rviz.launch.py`** (15 lines)

- One `bl.node("rviz2", "rviz2", params={"use_sim_time": True})`. No RViz
  config file; the header says to set Fixed Frame and add displays by hand.
- F06 stage 5 shows the sim in dome_viz instead. Nothing depends on this
  file.

**Worlds (`worlds/`)**

- Three exist, not two: `multi_room.world` (211 lines), `simple_room.world`
  (154), and **`narrow_door.world` (242)**, which F06 and the inventory do
  not mention.
- All three load the same four system plugins: Physics, Sensors,
  SceneBroadcaster, UserCommands (`multi_room.world:29-34`, and the same in
  the other two).
- Spawn point per world is in `dome_nav/utils.py` (`WORLD_SPAWN_XY`,
  `world_spawn_xy`, defaulting to (0, 0) for an unknown name).
- `world_name` is a bare name, resolved as `<name>.world` in dome_nav's
  share directory. There is no default; `require_world_name` raises when
  it is empty.

**Params**

- `config/mapper_params_online_async_sim.yaml` (96 lines): `base_frame:
  base_footprint`, `odom_frame: odom`, `scan_topic: /scan`, `mode: mapping`.
- `config/nav2_params_explore_sim.yaml` (530 lines): `robot_base_frame:
  base_link` for the costmaps and controller, `base_frame_id:
  base_footprint` for the collision monitor, `enable_stamped_cmd_vel:
  false` (Twist), `cmd_vel_in_topic: cmd_vel_smoothed`,
  `cmd_vel_out_topic: cmd_vel`.

**`simhowto.md` is gone.** It was deleted on 2026-11-28 (chore at
`dome_nav/process/04-tasks/chores.md:65`; commit `f39ad8d`). The
troubleshooting content that survived is in `dome_nav/process/02-doc/notes.md`,
section *Sim troubleshooting* (line 183, marked "Not re-run since"). F06's
"Why" list, its Demo setup (`simhowto.md`) and TF06.0, TF06.5 and TF06.8 (then TF06.7) all
still cite it. The "sim values that `simhowto.md` passes by hand" that TF06.5
means to start from are now the argument defaults in
`sim_explore_node.launch.py` and `sim_nav_full.launch.py`.

### Survey: sim URDFs against dome2's model

**Compared:** `dome2/config/dome3.urdf` (307 lines, generated from
`dome3.durdf`, 215 lines), `dome_nav/config/dome3_sim.urdf` (297 lines),
`dome_nav/config/minimal_sim.urdf` (230 lines).

**`dome3_sim.urdf` against `dome3.urdf`**

- **Same dimensions and joint origins** where they exist: base_link
  cylinder r 0.15 and l 0.003, base_footprint to base_link z 0.07, wheels
  r 0.035 and l 0.0175 at (0.1, plus or minus 0.125, -0.035), caster at
  (-0.12, 0, -0.055), laser post (-0.08, 0, 0.04), laser (-0.08, 0, 0.105)
  with rpy 0 0 -pi/2, camera (0.13, 0, 0.075) with the same rpy. Frame and
  joint names match.
- **Left out:** the debug axis markers `imu_forward_link`,
  `imu_left_link`, `imu_up_link`, `laser_forward_link`, `laser_left_link`,
  `laser_up_link`, `origin_marker_link`, and their six-plus-one joints
  (diff of link and joint names). None is a frame the stack uses as far
  as this survey shows (not checked against every package).
- **Added:** inertia on the dynamic links, wheel friction (mu 1.0) and a
  frictionless caster, plus three Gazebo plugins:
  - `gz-sim-diff-drive-system` (`dome3_sim.urdf:235-256`): wheel
    separation 0.25, radius 0.035, max 0.3 m/s linear and 1.5 rad/s
    angular, acceleration limits 1.0 and 2.0, `/cmd_vel` in, `/odom` and
    `/tf` out, frames `odom` and `base_footprint`. **No command timeout
    parameter is set**, which fits the latched-command runaway in the
    earlier results.
  - `gz-sim-joint-state-publisher-system`, topic
    `/model/dome2/joint_state`.
  - a `gpu_lidar` sensor on `laser`: 455 samples, 360 degrees, 10 Hz,
    0.12 to 12 m, gaussian noise 0.01, `<visualize>true</visualize>`,
    topic `/scan`.
- **Stale header comment:** it says Harmonic and gz-sim 8, and the header's
  laser offset (-0.08) disagrees with a comment in the same file that says
  -0.15 (line 178). The joint at line 200 uses -0.08, matching dome3.urdf.

**`minimal_sim.urdf` is a different robot.** Its own header says it is
diagnostic-only and "not used by any production launch file".

- Wheels at (0.15, plus or minus 0.15, -0.07), caster at (-0.15, 0, -0.08),
  laser at (0, 0, 0.1) with no post, base_link z 0.05.
- It is `sim_robot.launch.py`'s **default** (`urdf_name="minimal_sim.urdf"`),
  so the sim as last run (2026-12-09 results above) had a model with a
  different wheel separation (0.30 against 0.25) and laser position than
  the robot. The wheel separation set in its DiffDrive plugin was not read
  here (unverified).

**What a sim variant of `dome3.urdf` needs, from the above:** the two
physical additions (inertia and friction) and the three plugin blocks;
the durdf generator's handling of `<gazebo>` blocks was **not checked**
(unverified). The gz sensor frame is named
`dome2/base_footprint/lidar` (`sim_robot.launch.py:46-52`), which is why
the extra static transform exists.

### Check of the VM (read-only, 2026-12-10)

`hostname` printed `vm`.

- **Gazebo:** `gz sim --version` printed `Gazebo Sim, version 9.7.0`
  (that is the Ionic generation, gz-sim 9; the sim URDF header says
  Harmonic, gz-sim 8). `gz` is `/opt/ros/kilted/opt/gz_tools_vendor/bin/gz`.
- **Packages (dpkg -l):** `ros-kilted-ros-gz-bridge`, `-ros-gz-sim`,
  `-ros-gz-image`, `-ros-gz-interfaces` all 2.1.19; `ros-kilted-gz-sim-vendor`
  0.2.6 plus the other `gz-*-vendor` packages; `ros-kilted-nav2-bringup`
  1.4.2, `-nav2-collision-monitor` 1.4.2, `-slam-toolbox` 2.9.0.
  `ros_gz_sim_demos` and `ros-kilted-ros-gz` (the metapackage) are not
  listed.
- **twist_mux:** `ros-kilted-twist-mux` 4.5.0 and `-twist-mux-msgs` 3.0.1
  installed. dome2's `package.xml` has `<exec_depend>twist_mux`.
- **topic_tools:** no `topic_tools` package in dpkg and no
  `topic_tools` directory under `/opt/ros/kilted/share`: **not installed**.
- **better_launch:** 1.0.2 (`pip list`), source at
  `/home/pitosalas/ros2_ws/src/better_launch`, CLI `bl` at
  `/home/pitosalas/ros2_ws/install/better_launch/bin/bl`.
- **better_launch's gazebo module:** `better_launch/gazebo.py` exists.
  `gazebo_launch` finds `ros_gz_sim`'s `gz_sim.launch.py` and includes it
  with `gz_args` (lines 84-132); `get_gazebo_version` returns `"gz"` unless
  an env variable names `fortress` (lines 35-53). `spawn_model` uses
  `ros_gz_sim` (line 360). `GazeboBridge` has `clock_bridge()` and
  `joint_state_bridge(model)` helpers (lines 628, 640). The module
  therefore works with the installed `ros_gz_sim`; **it has not been run
  against Gazebo 9.7.0 on this VM in this survey** (the 2026-12-09 run in
  the earlier results did start a sim, which is the only evidence).
- **No `gz sim` process running** at survey time (`pgrep -af "gz sim"`
  matched only the survey's own shell).
- **dome2 has no `vm_sim.launch.py` yet** (`launch/` holds base, dev,
  drivers, explore, pad, semantic, station), and its `package.xml` lists no
  `ros_gz` dependency (only the lines grepped: dome_telemetry, dome_pad,
  twist_mux, python3-yaml were visible among the `exec_depend`s).

### What the survey shows is wrong or stale in F06 and TF06

- **`simhowto.md` no longer exists** (see above). F06's Why list and Demo
  setup, TF06.0, TF06.5 and TF06.8 (then TF06.7) still cite it.
- **Three worlds, not two:** `narrow_door.world` exists.
- **"Gazebo must be installed (whether it is has not been checked)"** in
  F06's Demo: it is installed (Gazebo Sim 9.7.0, ros_gz 2.1.19).
- **`topic_tools` is still not installed**, as F06 says; nothing in the
  sim files read here needs it.
- **TF06.1 says "F05's convention (better_launch only, literal defaults)"**,
  and the sim files already are better_launch. TF06.8's (then TF06.7's) convention test
  exemption (`KNOWN_EXCEPTIONS`) will need its `sim_*` entry removed when
  those files go.
- **`dome_nav`'s `launch_units.py` already starts slam, Nav2 and the
  explorer** with a `sim_time` flag, so the dome_nav `sim_slam`,
  `sim_nav2` and `sim_explore_node` files duplicate it except for their
  params files.
- **The model the sim last ran with (2026-12-09) was `minimal_sim.urdf`**,
  not `dome3_sim.urdf`, because it is `sim_robot.launch.py`'s default.

### Decision (a): the sim URDF

**Option A1: generate from `dome3.durdf`, adding Gazebo blocks.**

- The sim model has the real robot's geometry by construction; a change
  in `dome3.durdf` reaches the sim.
- Needs a place for the Gazebo blocks (the durdf format's support for
  `<gazebo>` extensions was not checked) and inertia values, which
  `dome3.urdf` lacks (`dome3_sim.urdf` header: "required for Gazebo
  physics").
- Test (TF06.2) can compare link and joint names with `dome3.urdf`.
- More work before stage 1 runs; TF06.1 would have to use something else
  meanwhile, or wait.

**Option A2: adopt `dome_nav/config/dome3_sim.urdf` for now.**

- It already has the plugins, inertia and friction, and its link, joint
  and dimension values equal `dome3.urdf` apart from the seven debug
  marker links (see above).
- It is a hand-kept copy: a later change to `dome3.durdf` does not reach
  it, and its header comment is stale (Harmonic, laser offset).
- It lives in dome_nav, so dome2's `vm_sim.launch.py` would reference
  another package's config file, not a dome2 file.
- F06 says the robot model comes from dome2; A2 is an interim exception.

**Option A3: keep `minimal_sim.urdf` (the current default).**

- Works, as of 2026-12-09, but it is a different robot (wheel separation,
  laser position). Its header says it is diagnostic only. Listed for
  completeness; F06 already says the model comes from dome2.

### Decision (b): the fate of dome_nav's `sim_*.launch.py`

The convention (`stack/launch_conventions.md`, *File names* and *Two
levels*): a package has `robot.launch.py` or `remote.launch.py` and
nothing else; variants are arguments, never a second file; anything
combining DOME packages is global and lives in dome2.

**Option B1: fold everything into `vm_sim.launch.py`.**

- dome2's file would start Gazebo, spawn, bridge, `robot_state_publisher`
  and the laser transform itself, and `bl.include` dome_nav for slam, Nav2
  and the explorer.
- dome_nav then loses all six `sim_*` files (and the `KNOWN_EXCEPTIONS`
  entry); its sim params, worlds and URDFs stay as data files.
- **For the includes to work, dome_nav's `remote.launch.py` has to pick
  the sim params files.** Its units use real-robot params
  (`SLAM_CONFIG`, `NAV2_EXPLORE_CONFIG = "nav2_params_explore_real.yaml"`,
  `EXPLORER_PARAMS` in `dome_nav/launch_units.py`). Nav2 is also
  robot-only there ("robot.launch.py" offers `nav2`; `remote.launch.py`
  does not, `REMOTE_UNITS = ("slam", "explorer")`). So the sim needs
  either a `sim` argument (bool or file-name) on `launch_units`, or Nav2
  added to the remote units.
- The wait for `map` to `odom` between SLAM and Nav2 would have to move to
  dome2 (a function call inside a launch body, which F13 files avoid:
  they are a plain list of `bl.include`).

**Option B2: keep the pieces in dome_nav, as arguments.**

- Add a `sim` (or `sim_time` plus params file) argument to dome_nav's
  `remote.launch.py` and `robot.launch.py`; `vm_sim.launch.py` includes
  `bl.include("dome_nav", "remote.launch.py", unit="slam")` and so on.
- Gazebo, spawn and bridge are not nav functions. They have no home under
  the rule in dome_nav, so they go in dome2 either way (`vm_sim.launch.py`
  itself, or a dome2 file it includes); `sim_robot.launch.py` cannot stay
  as is under the file-name rule.
- Compare `unit=` values: a `unit="sim_robot"` would put Gazebo in a nav
  package; a boolean `sim` on slam/nav2/explorer is less of a stretch.

**Option B3: leave the `sim_*` files and `sim_nav_full` as they are and
have `vm_sim.launch.py` include `sim_nav_full`.**

- Least work. It breaks the file-name rule (the `KNOWN_EXCEPTIONS`
  entry stays) and the F06 decision that the top level is dome2's, and
  `sim_nav_full` is untested.

### Decision (c): does the sim run twist_mux

Evidence is above (the 2026-12-09 hand run) and in
`dome2/config/twist_mux.yaml`, `dome_nav/config/nav2_params_explore_sim.yaml:448`
and `dome2/launch/drivers.launch.py` (robot-only start of `twist_mux`).

**Option C1: run `twist_mux` in the sim.**

- Start it with `config/twist_mux.yaml` and `use_sim_time: True`
  (`twist_mux` defaults to wall clock; its timeouts are 0.5 s).
- Move the sim collision monitor's output from `cmd_vel` to
  `cmd_vel_nav2`, which is the `nav` input in `twist_mux.yaml`. That is a
  change to the sim params file, so sim and robot share one velocity path
  and `make check-cmd-vel` can run against the sim.
- The page's arrows and Stop work (shown by hand on 2026-12-09), and F14's
  single gate holds.
- Needs a sim command watchdog anyway: when every mux input times out,
  `twist_mux` goes silent and Gazebo's diff drive latches the last command
  (measured: 0.15 m/s indefinitely, 5.3 m odom drift). It has no timeout
  parameter in `dome3_sim.urdf`; how to expire commands in this Gazebo
  version is unverified.
- It adds a dependency of the sim launch on dome2's `config/twist_mux.yaml`
  (dome2 owns both, so this is inside the rule).
- `twist_mux` is installed (4.5.0), as is its message package.

**Option C2: no `twist_mux` in the sim; the page is view-only.**

- Nav2's collision monitor keeps writing `/cmd_vel` straight to the
  bridge; no change to the sim params.
- `/cmd_vel_page` and `/cmd_vel_stop` have no subscriber, so the page
  cannot drive or stop the sim robot. F06 stage 5's "arrows move the robot,
  Stop halts it" demo step and TF06.6's mux-dependent tests would change
  to a README note.
- The sim has a path to `/cmd_vel` that the robot does not (`/cmd_vel` has
  a publisher other than `twist_mux`), so the sim cannot exercise F14's
  gate, and `make check-cmd-vel` cannot pass against it.
- The latched-command runaway applies to any other `/cmd_vel` publisher
  that stops, so a watchdog is arguably still wanted; with Nav2 alone
  publishing it is the same exposure as the robot's Nav2 without firmware
  expiry.

**Option C3: a hybrid** with `twist_mux` running for the page inputs only
and Nav2 left on `/cmd_vel` (what the 2026-12-09 hand run did).

- Works for the page, but two publishers on `/cmd_vel` (`twist_mux` and
  the collision monitor), and Stop does not block Nav2. This is the state
  F14 forbids on the robot (`launch_conventions.md`, *Never publish
  `/cmd_vel`*).

No recommendations are given here, by instruction; the decisions are the
user's.

### Recommendations (architect, Fable) and the user's decision, 2026-12-10

**The user accepted all three recommendations.** The architect read this
survey and the files behind it, read-only.

- **(a) Copy `dome3_sim.urdf` into dome2's `config/`, guarded by a parity
  test; defer generation.** The durdf generator is not on the VM (no
  `~/durdf`, no pip package), and `dome3.urdf` has no `<inertial>`. A test
  on link names, joint names and origins enforces one robot model.
  Decision (c) edits the diff drive's topic anyway, so the file should be
  dome2's. Generation wins if durdf can emit inertia and `<gazebo>` blocks
  (unverified), or if the model changes often.
- **(b) Gazebo side inline in `vm_sim.launch.py`; nav side from `dome_nav`'s
  `robot.launch.py` units; delete the six `sim_*` files last.** Gazebo,
  spawn, bridge, `robot_state_publisher` and the laser transform are the
  sim's drivers; `drivers.launch.py` already uses `bl.node` in a dome2
  file. Using `robot.launch.py` keeps Nav2 and its collision monitor and
  leaves `REMOTE_UNITS` alone. The `map → odom` wait goes inside the Nav2
  unit, warning on timeout; it needs `bl.shared_node`, which the test fake
  lacks. Cost: sim params selections in `launch_units.py`, and sim Nav2 in
  the F42 container, untried in sim.
- **(c) Run `twist_mux` in sim.** The real params already write
  `cmd_vel_nav2` (`nav2_params_explore_real.yaml:379`); the sim file needs
  the same change (`:448`). The hybrid from the 2026-12-09 hand run is the
  state F14 forbids; view-only drops stage 5 and `make check-cmd-vel`.
  Cost: `use_sim_time: True` and a repeated five-line `twist_mux` block.
- **The watchdog goes downstream of `/cmd_vel`**, like the firmware: read
  `/cmd_vel`, republish to e.g. `/cmd_vel_base` for the diff drive. A
  watchdog publishing on `/cmd_vel` would be a second publisher and break
  (c). A DiffDrive command timeout in gz-sim 9 would replace it
  (unverified).

**Corrections to the survey above:**

- `minimal_sim.urdf`'s plugin has wheel separation 0.3 and radius 0.03.
- Sim and real Nav2 differ by more than the params file: sim Nav2 has no
  container, and the two params files differ by 113 lines.
- `dome3_sim.urdf`'s header also cites a nonexistent
  `sim_explore.launch.py` and `/model/dome2/cmd_vel` bridge topics.
- "F13 files avoid function calls" is a convention only; the test does not
  check it.

**Decision (d), the user, 2026-12-10:** a separate `sim` argument on
`dome_nav`'s `robot.launch.py` selects the sim params. `sim_time` is not
overloaded: it is also used for bag replay, which needs the real params.


## TF06.1–TF06.7 — the sim built and run on the VM (2026-12-10)

All runs on the VM, `ROS_DOMAIN_ID=42`, `LIBGL_ALWAYS_SOFTWARE=1`, headless
(`BL_UI=false`). The robot was up on domain 0 throughout.

### Stage 1: robot in a world (TF06.1, with TF06.2 brought forward)

- **The robot shares domain 0 with the VM.** Before any sim run, `ros2 topic
  list` on the VM showed the robot's `/cmd_vel`, `/odom/unfiltered`,
  `/imu/data` and `/battery`.
- **Refusal checked:** with `ROS_DOMAIN_ID` unset, `vm_sim.launch.py` logged
  its boxed reason and started nothing.
- `/scan` 10.0 Hz, `/odom` 20.0 Hz, `/clock` 99.9 Hz. TF reaches `laser`
  (`odom → laser` -0.08, 0, 0.175) and the Gazebo lidar frame.
- **Isolation:** on domain 0 the VM saw only the robot's topics; none of the
  sim's (`/clock`, `/cmd_vel_base`, `/model/...`).
- **gz-sim 9.7's DiffDrive has no command timeout** (its parameter names,
  from `libgz-sim9-diff-drive-system.so`), so the watchdog is a node.
- **Watchdog:** `/cmd_vel` at 0.1 m/s for 10 s gave `/odom` 0.1 m/s; 6 s
  after the publisher stopped, `/odom` read 0.0. Timeout 200 ms, the
  firmware's (`linorobot2_hardware/firmware/src/firmware.cpp:202`).

### Stages 2–4: slam, Nav2, exploration (TF06.3–TF06.5)

- slam_toolbox `active`, `/map` publishing.
- `bt_navigator` and `collision_monitor` `active`. A NavigateToPose goal
  1 m ahead: `SUCCEEDED`.
- **The explorer is started by the `/explore_area` action**, not an
  `exploration_start` intent: dome_mission turns the intent into the action,
  and mission is not in the sim.
- **Exploration:** 100.3 m² mapped in 2.5 min of `multi_room`, 2 frontiers
  left. The telemetry's `session_start` shows the sim tuning from
  `explorer_sim.yaml` (min_frontier_dist 0.9, max_frontier_dist 15.0,
  min_frontier_size 5, clearance_margin_m 0.05).

### The Gazebo GUI starves Nav2

- **First full run, with the GUI:** the GUI took about 460% CPU (load 8.5
  on 8 cores). Nav2's lifecycle manager logged `CRITICAL FAILURE: SERVER
  collision_monitor IS DOWN after not receiving a heartbeat for 4000 ms` and
  took Nav2 down; an exploration then stalled after `session_start`.
- **Headless (`gz sim -s`), now the default:** load 2.4 while exploring, no
  heartbeat failure. `--gui True` shows the window.

### Stage 5: velocity path (TF06.6)

- `make check-cmd-vel`'s check first failed: `docking_server, twist_mux`.
  Upstream `navigation_launch.py` loads `docking_server` with no `cmd_vel`
  remap and no way to leave it out. The user chose to keep upstream's launch
  (2026-12-10); `cmd_vel_check.py` now allows it as a known idle publisher.
  **The robot very likely has the same second publisher** (same upstream
  file); not checked there.
- After the change: `OK /cmd_vel publishers: docking_server, twist_mux`.
- `/cmd_vel_page` at angular 0.5 reached `/cmd_vel_base` as 0.5; with
  `/stop` true nothing reached it; after release and the publisher's end,
  `/odom` angular read 0.0.

### Stage 6: station beside the sim (TF06.7)

- `station.launch.py --sim_time True` on domain 42: `dome_viz_bridge`
  (`use_sim_time` true), `llm_node`, `pad_buttons`; the page answers HTTP 200
  on port 8080. **Not yet looked at in a browser.**
- `llm_node` and `pad_buttons` run on wall time. Neither uses timestamped
  sensor data, so this is right; nothing changed.
- A question on `/voice/llm_text` got a reply on `/voice/llm_reply`: "Sorry,
  I couldn't reach my brain just now." The Claude call failed with 400:
  **the Anthropic account's credit balance is too low.** The sim path works.

### Stopping a headless run

- **SIGINT to a `bl` started without a terminal leaves its nodes running.**
  better_launch starts each node in its own session, so neither its exit
  nor a signal to `bl`'s process group reaches them. Three runs' worth of
  nodes piled up (load 16) before this was found; a leftover Gazebo also
  logged "Another world of the same name is running". Stopped by PID.
- In a terminal, Ctrl-C goes through better_launch's UI. Under systemd
  (`dome-base.service`) the whole cgroup is stopped.

## TF06.8 — dome_nav's old sim files deleted (2026-12-10)

- Deleted from dome_nav: `sim_robot`, `sim_slam`, `sim_nav2`,
  `sim_explore_node`, `sim_nav_full`, `sim_rviz` (`.launch.py`), and
  `config/dome3_sim.urdf` and `config/minimal_sim.urdf`. Also its
  `TestSimNavFullLaunch` test.
- **This breaks `dome_mission`'s `mission_explore.launch.py` sim mode**,
  which includes `sim_nav_full`; the user accepted that (2026-12-10). The
  file was already a known exception waiting on dome_nav I13.
- dome2's `KNOWN_EXCEPTIONS` entry for `sim_*.launch.py` removed, with its
  line in `stack/launch_conventions.md`; the inventory marks the six files
  deleted.
- dome_nav's `notes.md`, `spec.md` and `tunable_parameters.md` now point to
  `vm_sim.launch.py`. Its literate docs (`X07-sim_debug_launch_files.md`,
  `01-utils.md`) are left for `/literate`.
- Tests: dome2 278 passed, dome_nav 535 passed (`pytest test`).


## TF06.11 — `house` on the VM (2026-12-10)

The user ran `vm_sim.launch.py --world_name house` and station; exploration
of map `house1` started 10:31. Sampled every ~26 s for 10 min (read only):

- **Real-time factor 1.00 throughout.** Load average 2.1–4.7 on 8 cores,
  typically 3–4 while exploring. `bt_navigator` active throughout.
- **24 goals in 9 min: 23 reached, 1 timed out.** The run was still going
  at the end of the sample.
- The user: "it's working well".

## The page's arrows were off in the sim (found 2026-12-10, fixed)

- Station's log on the `house` run: `teleop stays off: this is a replay`.
  dome_viz's bridge turned teleop and the master stop off whenever it ran on
  sim time, because sim time used to mean a bag replay.
- **The stage-5 check above did not catch it:** it published
  `/cmd_vel_page` by hand, bypassing the page.
- **Fix, in dome_viz:** a separate `replay` argument and parameter turns
  teleop and the master stop off; `sim_time` is only the clock (as with
  dome_nav's `sim`, decision d). `make replay` passes `--replay True`.
  Tests: dome_viz 263 passed, including a new one that sim time alone still
  drives.
- **Not yet checked by clicking the arrows** on the sim; that is TF06.10.

## Explorer findings from the `house` run

Filed in dome_nav: **I35** (a goal at the map's edge, 4,400 NavFn
`worldToMap failed` errors in 55 s, goal still reached) and new evidence in
**I24** (goal #28 re-sent 0.01 m from the failed #27 after the one-time
blacklist clear). The run: 25 of 28 goals reached in about 12 minutes,
ended `NO_TARGETS_BLOCKED`.

## TF06.12 — `make sim` and `make sim-explore` (2026-12-10)

- **`make sim WORLD=house MAP=tf0612`** on the VM, headless: one launch
  started Gazebo, slam, Nav2, the explorer and station. **One**
  `explore_manager`; `/dome_viz_bridge` `use_sim_time` True; "teleop is
  on"; `bt_navigator` active; page HTTP 200; `llm_node` and
  `pad_buttons` up.
- **`make sim-explore`**: goal accepted; explored area 0 → 4.3 m² within
  40 s. With no sim: "No /explore_area on domain 42. Start the sim first"
  after 5 s.
- **Found and fixed on the way:**
  - better_launch passes the **top-level** file's arguments, defaults
    included, to every include (`wrapper.py:325`, `launcher.py:2220`).
    `vm_sim`'s `explorer=True` would have started a second explorer from
    station, and station's includes would have lost `sim_time`. Now
    `vm_sim` includes station with `pass_launch_func_args=False`, and
    station passes `sim_time` and `map_name` to its includes explicitly.
  - `ros2 action list` can't tell if the sim is up: through the daemon it
    lists a stopped sim's action (send_goal then hung), and with
    `--no-daemon` it misses a running one (0 of 5 tries). The check is
    now `ActionClient.wait_for_server(timeout_sec=5)`, in
    `dome2/explore_server_up.py` (first written inline in the Makefile,
    moved out at the user's request so ruff and tests cover it).
- Tests: dome2 286 passed. The test map `tf0612` was deleted.
