# dome2

The hub of the DOME robot's software: it launches the whole system, on the robot and on the remote computer, from independent subsystem packages. It also holds the stack's package registry and the docs about the stack as a whole.

**For the whole stack, start at [`stack/README.md`](stack/README.md)**: the two computers, every package, and how to set up the remote one.

The DOME packages and where each one runs are in the [package table](stack/README.md#packages). dome2 also launches two outside packages: `linorobot2_bringup` (base driver, EKF, URDF) and `foxglove_bridge`.

## Launch files

dome2 owns only the top-level launchers and the driver bringup. Every other DOME subsystem is a package's own `robot.launch.py` or `remote.launch.py`, included directly ([`stack/launch_conventions.md`](stack/launch_conventions.md)).

| File | Purpose |
|---|---|
| `robot.launch.py` | The robot: chosen subsystems in one command |
| `remote.launch.py` | The remote computer: the same, with its own subsystems |
| `drivers.launch.py` | Base driver + EKF + URDF state publisher (the `drivers` subsystem) |

**Presets** are the short way to start a common run. Type the same `--preset` on the robot and the remote computer; each starts its own half:

```bash
bl dome2 robot.launch.py --preset "explore-split voice viz" --map_name kitchen
bl dome2 remote.launch.py --preset "explore-split voice viz" --map_name kitchen
```

| Run | Command on each computer | `--map_name` |
|---|---|---|
| Yellow Pad, with voice | `--preset pad` | no |
| Explore, all on the robot | `--preset explore` (robot only) | yes |
| Explore, explorer on the remote | `--preset explore-split` | yes |
| Semantic mapping | `--preset semantic` (robot only) | yes |
| Drivers, control, vision | `--preset dev` (robot only) | no |
| Drivers alone | `--preset drivers` (robot only) | no |
| Add services to any of them | `--preset "explore-split voice viz"` | as the activity |

Services are `voice`, `viz`, `foxglove` and `battery`. The full table is in [`stack/launch_conventions.md`](stack/launch_conventions.md#presets). A wrong or ambiguous preset or option lists what is allowed and starts nothing.

`--options "d c vi"` selects subsystems one by one, by any unambiguous prefix, alone or added to a preset.

### Robot subsystems

| Subsystem | Launches |
|---|---|
| `drivers` | `dome2 drivers.launch.py` (micro-ROS agent, EKF, URDF, lidar) |
| `slam` | `dome_nav robot.launch.py` (SLAM mapping; needs `--map_name`) |
| `nav2` | `dome_nav robot.launch.py` (Nav2, with the explore config) |
| `explorer` | `dome_nav robot.launch.py` (frontier explorer, idle until it gets a goal; needs `--map_name`) |
| `announcer` | `dome_nav robot.launch.py` (spoken navigation announcements) |
| `control` | `dome_control robot.launch.py` (behavior manager, telemetry, spin survey) |
| `vision` | `dome_vision_ros robot.launch.py` (OAK-D object detection) |
| `semantic` | `dome_semantic robot.launch.py` (semantic map; needs `--map_name`) |
| `voice` | `dome_voice robot.launch.py` (voice input and speech output) |
| `foxglove` | `foxglove_bridge foxglove_bridge_launch.xml` (port 8765) |
| `battery` | `dome_telemetry robot.launch.py` (battery telemetry from the UPS) |
| `pad` | `dome_pad robot.launch.py` (Yellow Pad: rosbridge on port 9090, teleop, joystick watchdog) |

### Remote subsystems

| Subsystem | Launches |
|---|---|
| `viz` | `dome_viz remote.launch.py` (live map view on port 8080, with drive arrows) |
| `voice` | `dome_voice remote.launch.py` (LLM node: Whisper and Claude) |
| `pad` | `dome_pad remote.launch.py` (the Yellow Pad's button node; needs `voice` for its Joke key) |
| `slam` | `dome_nav remote.launch.py` (needs `--map_name`) |
| `explorer` | `dome_nav remote.launch.py` (needs `--map_name`) |

### Options and arguments

On the robot, `slam` and `semantic` both start with `s`, so use `sl` and `se`; `vision` and `voice` are `vi` and `vo`. `slam` and `explorer` are offered on both computers: start each on one only.

`--is_interactive` then asks yes or no for every subsystem of that launcher, with the ones you chose as the default. It still needs a valid `--preset` or `--options`.

**The explore presets don't start exploring by themselves.** The explorer waits for a goal:

```bash
ros2 action send_goal --feedback /explore_area dome_nav_msgs/action/ExploreArea "{map_name: ''}"
```

**Arguments for the subsystems.** `--map_name` and `--sim_time` are passed on to every included file that declares the same name. On the robot, dome_nav takes both and dome_semantic takes `--map_name`. So one command runs a semantic-mapping session:

```bash
bl dome2 robot.launch.py --options "d b sl vi se" --map_name kitchen
```

`remote.launch.py` takes both the same way: `--map_name` for dome_nav, `--sim_time` for dome_nav and dome_viz.

**`viz` includes the page's drive arrows**, which publish `/cmd_vel`. The page has no login, so anyone who can open it can move the robot, and nothing arbitrates between it, the pad and Nav2. For view only, run `bl dome_viz remote.launch.py`.

## Environment variables

| Variable | Default | Used for |
|---|---|---|
| `ANTHROPIC_API_KEY` | _(none)_ | Claude API key; `voice` on the remote computer won't start without it |
| `ROBOFLOW_API_KEY` | _(none)_ | Roboflow model download; `vision`'s default config fails to load without it |
| `LINOROBOT2_LASER_SENSOR` | _(none)_ | Lidar model, for `drivers`; unset, no lidar driver starts |
| `DOME_PIPER_BIN` | `piper` | The Piper speech program, for `voice` on the robot |
| `DOME_PIPER_MODEL_PATH` | _(none)_ | Piper's voice model, for `voice` on the robot |
| `DOME_HOME` | `~/.dome` | Where dome_nav saves maps, in `slam_maps/` |

Config files are not chosen by environment variable ([`stack/config_conventions.md`](stack/config_conventions.md)).

## Prerequisites

- ROS 2 Kilted
- `better_launch` package in workspace
- The DOME packages: `make clone` (below)
- On the robot: `linorobot2` and `micro_ros_agent` in workspace; `robot_localization`, `slam_toolbox`, `nav2_bringup`, `rosbridge_server`, `teleop_twist_joy` and `foxglove_bridge` installed, each only for the subsystems that use it
- Hardware: ESP32 base at `/dev/esp32`, a lidar (for `slam` and `nav2`), OAK-D camera (for `vision`)

## Stack commands

`make clone`, `make pull` and `make status-repos` act on every DOME package; see [`stack/README.md`](stack/README.md#cross-package-operations).

## Build

```bash
cd ~/ros2_ws
colcon build --symlink-install --packages-select dome2
source install/setup.bash
```

That builds dome2 alone. The subsystems it launches must be built too: leave out `--packages-select dome2` the first time.

## Usage

```bash
bl dome2 robot.launch.py --preset dev           # drivers + control + vision
bl dome2 robot.launch.py --options "d f"        # drivers + Foxglove bridge, by prefix
bl dome2 robot.launch.py                        # list the presets and subsystems
bl dome2 remote.launch.py --preset "voice viz"  # on the remote computer: the LLM node and the viewer
```

## Config files

| File | Purpose |
|---|---|
| `config/dome3.durdf` | Source of the robot description; edit this one |
| `config/dome3.urdf` | Robot URDF, generated from `dome3.durdf`; don't edit by hand |
| `config/ekf.yaml` | `robot_localization` EKF parameters (30 Hz, 2D mode) |

## License

MIT — see [LICENSE](LICENSE)
