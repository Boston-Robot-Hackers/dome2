# dome2

The hub of the DOME robot's software: it launches the whole system, on the robot and on the remote computer, from independent packages. It also holds the stack's package registry and the docs about the stack as a whole.

**For the whole stack, start at [`stack/README.md`](stack/README.md)**: the two computers, every package, and how to set up the remote one.

## Before you start

### Prerequisites

- ROS 2 Kilted
- `better_launch` package in workspace
- The DOME packages: `make pull` in this folder clones them
- `~/rosutils`, the shared shell setup, for the `dm` command
- On the robot: `linorobot2` and `micro_ros_agent` in workspace; `robot_localization`, `slam_toolbox`, `nav2_bringup`, `rosbridge_server`, `teleop_twist_joy`, `twist_mux` and `foxglove_bridge` installed, each only for the launch files that use it
- Hardware: ESP32 base at `/dev/esp32`, a lidar (for slam and Nav2), OAK-D camera (for vision)

### Build

```bash
cd ~/ros2_ws
colcon build --packages-select dome2
source install/setup.bash
```

That builds dome2 alone. The packages it launches must be built too: leave out `--packages-select dome2` the first time.

### Environment variables

| Variable | Default | Used for |
|---|---|---|
| `ANTHROPIC_API_KEY` | _(none)_ | Claude API key; `station.launch.py`'s LLM node won't start without it |
| `ROBOFLOW_API_KEY` | _(none)_ | Roboflow model download; vision's default config fails to load without it |
| `LINOROBOT2_LASER_SENSOR` | _(none)_ | Lidar model, for the drivers; unset, no lidar driver starts |
| `DOME_PIPER_BIN` | `piper` | The Piper speech program, for voice on the robot |
| `DOME_PIPER_MODEL_PATH` | _(none)_ | Piper's voice model, for voice on the robot |
| `DOME_HOME` | `~/.dome` | Where dome_nav saves maps, in `slam_maps/` |

Config files are not chosen by environment variable ([`stack/config_conventions.md`](stack/config_conventions.md)).

## Running the robot

### Quick start

```bash
dm base-log                  # robot: is base running? (Ctrl-C leaves it running)
dm explore MAP=kitchen       # robot: one activity, in a second terminal
dm station                   # remote: map view, LLM node
dm explore-start             # robot: start exploring. THE ROBOT MOVES
```

- **`dm help` lists every command**, by computer, with its options. `dm` works from any directory.
- **Base first.** Every activity assumes base is up: it starts the drivers, battery telemetry, the Yellow Pad's driving, the mission node and speech output, so the robot can always speak and the pad's Status button works. It listens only with `pad.launch.py`.
- **Then one activity** on the robot, and `dm station` on the remote computer.
- **`dm` refuses, and starts nothing,** for an option it doesn't know, a missing `MAP`, or the wrong computer.
- **Each run command prints the `bl` line it runs.** `bl dome2 <file>` still works by hand, and `bl dome2 <file> --help` lists a file's arguments. Reach any of them through `dm` with `ARGS`: `dm explore MAP=kitchen ARGS="--foxglove True"`. Booleans take a value. Check the spelling: `bl` ignores an argument it doesn't know.

### Common runs

| Run | On the robot | On the remote computer |
|---|---|---|
| Explore, all on the robot | `dm explore MAP=kitchen` (the camera is on with its detector off, for low things; `LOW=0` turns it off) | `dm station` (to watch) |
| Explore, steering around flat things too | `dm explore MAP=kitchen CLUTTER=1` | `dm station` |
| Explore, saying what is going on | `dm explore MAP=kitchen VOICE=1` | `dm station` |
| Explore, explorer on the remote | `dm explore MAP=kitchen ARGS="--explorer False"` | `dm station ARGS="--explorer True --map_name kitchen"` |
| Map by hand, goals from rviz2 | `dm slam MAP=kitchen` (no explorer; the camera is on with its detector off, and `LOW=0` turns the low marks off) | rviz2, "2D Goal Pose" |
| Label-free discovery, goals from rviz2 | `dm discover MAP=kitchen` (as `dm slam`, plus dome_semantic's discovery and naming; **sends object crops to Roboflow**, `NAMES=0` does not) | rviz2, "2D Goal Pose" |
| Drive on a saved map, goals from rviz2 | `dm nav2 MAP=kitchen` (set the pose first; the camera is on with its detector off; `LOW=0` turns the low marks off) | `dm rviz`: 2D Pose Estimate, then 2D Goal Pose |
| Semantic mapping | `dm semantic MAP=kitchen` | `dm station` (to drive) |
| The Yellow Pad's Status button | nothing beyond base | none |
| The Yellow Pad's Joke button | `bl dome2 pad.launch.py`, with dome_voice's `command_path: llm` | `dm station` |
| Voice commands | `bl dome2 pad.launch.py` | `dm station` |
| Vision only | `bl dome2 dev.launch.py` | none |

**`dm explore` doesn't start exploring by itself.** The explorer waits for a goal, which `dm explore-start` sends. `dm explore-start` then shows the progress; Ctrl-C there cancels the goal.

**`dm slam` and the map.** It resumes `MAP` if it is saved, from the dock where that map began, else starts a new one, and says which. Save with `dm save-map` in a second terminal before Ctrl-C: the save at shutdown fails under a launch (dome_nav I30). `dm save-map` says whether the pose graph was saved, or that it heard nothing. The `.pgm` and `.yaml` are written just after and are not reported.

**`dm discover`** treats the map as `dm slam` does. It names the objects: it starts dome_semantic's Roboflow model server on `127.0.0.1:8765`, which stops with the run. **A crop of each object goes to Roboflow over the internet**, and the server needs `ROBOFLOW_API_KEY` in the environment; without it `dm discover` starts nothing. `NAMES=0` runs without names and sends nothing. Each run is kept for scoring in its own folder, `~/.dome/discovery_runs/<MAP>/<date-time>` (when it started, local time), so a second run on the same map never writes over the first. One run uses one object pipeline: `discover` or `semantic`, never both.

**`dm nav2` reads the map and never changes it.** It needs `MAP.posegraph` and `MAP.data` in `~/.dome/slam_maps`, else it stops with one line. The robot is taken to be at the map's (0, 0), which is where odometry was zero (usually the last base start) and not where mapping began, until you set its pose in rviz2 ("2D Pose Estimate"); **a wrong or missing pose stays wrong with no warning**, so `dm nav2` reminds you every time. `dm rviz` (on the VM, `ROS_DOMAIN_ID=42 dm rviz` for the sim) opens `config/dome_nav.rviz`: the map, both costmaps, the global plan and the scan; no camera image.

**Marks left on the local costmap?** `dm clear-costmap` wipes them, from either computer. Nav2 marks again whatever the sensors still see. The saved map is not touched.

### Test patterns

**`dm pattern` drives a line, spin, square or circle, to check the robot's calibration.** Base must be up and Nav2 must not be. Clear the floor first: it does not avoid obstacles.

```bash
dm pattern NAME=line SIZE=2              # 2 m straight ahead
dm pattern NAME=spin TURNS=10            # 10 full turns to the left
dm pattern NAME=square SIZE=1 DIR=cw     # 1 m sides, turning right
dm pattern NAME=circle SIZE=1 LAPS=3     # 1 m across
```

- At the end it prints the motion it commanded beside what `/odom` measured. Measure the real motion with a tape: if `/odom` disagrees with the tape, the wheel calibration is off.
- Nothing corrects the robot on the way, so some drift is normal.
- The map page's Stop ends the run, and Release does not resume it. Ctrl-C stops it too.
- `ARGS="--linear 0.2 --angular 0.7"` sets the speeds (m/s, rad/s); those are the defaults.

### Starting base

**As a boot service (the usual way).** Install it once on the robot; it then starts at every boot:

```bash
dm base-install     # once; asks for the sudo password
dm base-restart     # after a pull and rebuild, or to start it again
dm base-stop        # stop it until base-restart or the next boot
dm base-log         # is it running? then follow its output
```

- Stop base with `dm base-stop`, not by killing its processes: a killed
  service is left `failed`.
- `sudo systemctl disable --now dome-base` stops it and takes it out of the boot.
- At boot it waits up to 60 s for a network address: started without one, base
  is never heard by the remote computer (grey lights on the map page). If Wi-Fi
  comes up later than that, run `dm base-restart`.
- After a change to `systemd/dome-base.service`, run `dm base-install` again.
- The service reads `~/.bashrc`, so it has the environment a terminal has.

**By hand**, when the service is not installed. Run it in its own terminal and leave it up:

```bash
bl dome2 base.launch.py
```

**Never both.** With the service active, don't run `base.launch.py` or `drivers.launch.py` by hand: that starts the drivers twice.

### What may run together

- **One of `explore`, `semantic` and `dev` at a time.** `explore` and `semantic` both start slam; `semantic` and `dev` both start vision.
- **`pad.launch.py` may run beside `explore` or `semantic`**, in a second terminal. That is what hears spoken commands while the robot maps.
- **Start the explorer on one computer only.**

### Driving

The pad drives whenever base is up, in every activity. Its Status button needs only base. Its Joke button asks the LLM node, so without `dm station` it goes unanswered; the reply is spoken only with `pad.launch.py` up and dome_voice's `command_path: llm`. Spoken commands need `pad.launch.py`.

**A remote checkout from before 2026-12-29 starts a second button node** from `station`, so every press is sent twice: `dm pull` and build dome2 and dome_pad there.

**Only `twist_mux`, in base, publishes `/cmd_vel`.** Every source has its own input topic, and the highest priority that spoke in the last 0.5 s wins:

| Topic | Source | Priority |
|---|---|---|
| `/cmd_vel_stop` | the map page's Stop: five zeros | 255 |
| `/stop` (lock, `std_msgs/Bool`) | the map page's Stop and Release | 200 |
| `/cmd_vel_pad` | the Yellow Pad | 100 |
| `/cmd_vel_page` | the map page's arrows | 90 |
| `/cmd_vel_control` | `dm pattern`, and dome_control's behaviors | 50 |
| `/cmd_vel_nav2` | Nav2, after its collision monitor | 10 |

- **Stop on the map page halts everything.** While `/stop` is true, nothing below it gets through: not the pad, not the arrows, not Nav2. Release lets them drive again.
- **A new velocity source gets its own `/cmd_vel_<source>` topic** and a line in `config/twist_mux.yaml`; it never publishes `/cmd_vel`.
- **`dm check-cmd-vel`**, with base up, checks that `twist_mux` is the only publisher of `/cmd_vel`.
- The page has no login, so anyone who can open it can move or stop the robot. For a view-only page, run `bl dome_viz remote.launch.py`.

### Arguments

| Argument | Files | Default | Effect |
|---|---|---|---|
| `--map_name <name>` | `explore`, `semantic`, `station` | none | The map slam saves and the explorer and semantic map record. Without it, a file that needs it starts nothing |
| `--explorer` | `explore` | `True` | `False` leaves the explorer out, to run it on the remote computer |
| `--explorer` | `station` | `False` | `True` starts the explorer on the remote computer |
| `--map_name` and the rest | `navigate` | | `--map_name` (required, a saved map), `--low_obstacles`, `--floor_clutter`, `--announcer`, `--foxglove`, `--sim_time`: as for `explore`. The camera always starts. `--detector`: as for `explore` (`dm nav2` sets `False`) |
| `--camera` | `explore` | `False` | `True` starts the camera alone (`dm slam` sets it) |
| `--detector` | `explore`, `navigate` | `True` | `False` starts the camera with its can/cup detector off (`dm explore`, `dm slam`, `dm discover` and `dm nav2` set it) |
| `--goals` | `explore` | `explorer` | `person` gives Nav2 the tolerances for a goal set in rviz2 (0.25 m, 0.25 rad), in place of the explorer's (0.5 m, any heading). `dm slam` sets it |
| `--low_obstacles` | `explore` | `False` | `True` (`dm explore`, `dm slam` and `dm nav2` set it unless `LOW=0`) starts the camera and marks things 4 to 30 cm high in Nav2's local costmap. The lidar sees nothing below about 17 cm |
| `--floor_clutter` | `explore` | `False` | `True` (`CLUTTER=1`) starts the camera and marks flat things on the floor there |
| `--discovery` | `explore` | `False` | `True` starts the camera with detection off and dome_semantic's discovery unit (`dm discover` sets it) |
| `--naming` | `explore` | `True` | With `--discovery`: start the model server and name the objects, which sends their crops to Roboflow. `False` (`NAMES=0`) does neither |
| `--announcer` | `explore`, `semantic` | `False` | Adds spoken navigation announcements (`VOICE=1`) |
| `--voice` | `base` | `True` | `False` leaves out speech output only. The mission node still starts, and listening is in `pad.launch.py` |
| `--foxglove` | `explore`, `semantic`, `pad`, `dev` | `False` | Adds the Foxglove bridge on port 8765 |
| `--bluetooth` | `base` | `False` | Also starts `joy_node`, for a pad flashed with the BLE build |
| `--viz`, `--llm` | `station` | `True` | `False` leaves that part out |
| `--sim_time` | `explore`, `semantic`, `station` | `False` | Use `/clock`, for bag replay |

### The simulation

The VM runs the robot in Gazebo (F06). **The sim must not reach the robot**: both use ROS 2, and the robot is on domain 0. The sim runs on domain 42; `vm_sim.launch.py` refuses domain 0.

```bash
# terminal 1: Gazebo, the robot, slam, Nav2, the explorer, and station (page, LLM)
dm sim WORLD=house MAP=house1    # WORLD: house (default), multi_room, simple_room, narrow_door; MAP defaults to WORLD

# terminal 2: start exploring (mission isn't in the sim, so no intent; the action directly)
dm sim-go
```

- **Both targets set `ROS_DOMAIN_ID=42` themselves.** Any other terminal needs `export ROS_DOMAIN_ID=42` to see the sim.
- **By hand**, `dm sim` is `ROS_DOMAIN_ID=42 bl dome2 vm_sim.launch.py --world_name house --map_name house1`. Add `--station False` to run station in its own terminal (`bl dome2 station.launch.py --sim_time True`).

- **Gazebo runs headless.** Its window renders in software on the VM and stalls Nav2; `GUI=1` (or `--gui True`) shows it anyway. The map page shows the sim without it.
- **Stages are arguments:** `--slam False --nav2 False --explorer False` starts the robot alone, with no `--map_name`. `--explore_params <file>` tunes the explorer from a file in dome_nav's `config/`.
- **`sim_cmd_watchdog`** stops the sim robot when commands stop for 200 ms, as the base firmware does; Gazebo's diff drive would otherwise keep the last command.
- **The Yellow Pad can't drive the sim**: its firmware connects to the Pi's address.

## How it works

dome2 holds **one launch file per activity**, plus base and the driver bringup. Each is a short list of includes of other packages' launch files, with an `if` for each optional part. There are no presets or options: you pick a file.

- **A package's launch file starts only its own nodes; only dome2 combines packages** ([`stack/launch_conventions.md`](stack/launch_conventions.md)).
- **Only `twist_mux`, started with the drivers, publishes `/cmd_vel`** (see *Driving*).
- **Only `base.launch.py` starts the drivers**, so activities can be stopped and restarted without them, and can't start them twice.
- **A file that needs `--map_name` refuses without it** and starts nothing.
- **Arguments pass through by name.** `--map_name` and `--sim_time` reach every included file that declares the same name.

### Launch files

| File | Computer | Starts | `--map_name` |
|---|---|---|---|
| `base.launch.py` | robot | drivers, battery telemetry, Yellow Pad driving, mission node, speech output | no |
| `explore.launch.py` | robot | slam, Nav2, explorer; the camera with `--camera`; `dm slam` runs it with no explorer; `dm discover` adds `--discovery` | yes |
| `navigate.launch.py` | robot | slam_toolbox localization on a saved map, Nav2, vision | yes |
| `semantic.launch.py` | robot | slam, vision, semantic map | yes |
| `pad.launch.py` | robot | voice input: spoken commands | no |
| `dev.launch.py` | robot | vision | no |
| `station.launch.py` | remote | map view, LLM node | only with `--explorer True` |
| `drivers.launch.py` | robot | the drivers alone; `base.launch.py` includes it | no |
| `vm_sim.launch.py` | remote | the robot simulated in Gazebo, and station; see *The simulation* | yes, unless `--slam False --explorer False` |

DOME's packages and where each one runs are in the [package table](stack/README.md#packages). dome2 also launches two outside packages: `linorobot2_bringup` (base driver, EKF, URDF) and `foxglove_bridge`.

### Config files

| File | Purpose |
|---|---|
| `config/dome3.durdf` | Source of the robot description; edit this one |
| `config/dome3.urdf` | Robot URDF, generated from `dome3.durdf`; don't edit by hand |
| `config/ekf.yaml` | `robot_localization` EKF parameters (30 Hz, 2D mode) |
| `config/twist_mux.yaml` | `twist_mux`'s inputs, priorities and the `/stop` lock |
| `config/dome3_sim.urdf` | The robot for Gazebo: a hand-kept copy of `dome3.urdf` with physics and plugins |

### Stack commands

`dm pull`, `dm status-repos` and `dm backlog` act on every DOME package; see [`stack/README.md`](stack/README.md#cross-package-operations).

## License

MIT — see [LICENSE](LICENSE)
