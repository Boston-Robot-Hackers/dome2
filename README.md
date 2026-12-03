# dome2

Top-level ROS2 launch orchestrator for the Dome robot. Composes the full system from
independent subsystem packages: drive/nav, vision (OAK-D + YOLO), voice control, and
Foxglove telemetry.

## System overview

```
dome2  (this package — launch orchestration only)
├── dome_control      — high-level robot control and CLI
├── dome_vision       — OAK-D camera + Roboflow YOLO inference
├── dome_voice        — wake-word → STT → intent → cmd_vel
├── linorobot2_bringup — base driver (ESP32 via micro-ROS), EKF, URDF
└── foxglove_bridge   — WebSocket telemetry on port 8765
```

## Launch files

dome2 owns only the top-level launchers and the driver bringup. Every other subsystem is a package's own `robot.launch.py`, included directly ([`stack/launch_conventions.md`](stack/launch_conventions.md)).

| File | Purpose |
|---|---|
| `robot.launch.py` | The robot: chosen subsystems in one command |
| `remote.launch.py` | The remote computer: `viz` (dome_viz), `voice` (dome_voice's LLM node), `pad` (dome_pad's rosbridge and button node), `slam` and `explorer` (dome_nav) |
| `drivers.launch.py` | Base driver + EKF + URDF state publisher (the `drivers` subsystem) |

**Presets** are the short way to start a common run. Type the same `--preset` on the robot and the remote computer; each starts its own half:

```bash
bl dome2 robot.launch.py --preset "explore-split voice viz" --map_name kitchen
bl dome2 remote.launch.py --preset "explore-split voice viz" --map_name kitchen
```

Activities are `pad`, `explore`, `explore-split`, `semantic`, `dev` and `drivers`; services are `voice`, `viz`, `foxglove` and `battery`. See [`stack/launch_conventions.md`](stack/launch_conventions.md), *Presets*. A wrong or ambiguous preset or option lists what is allowed and starts nothing.

`robot.launch.py`'s subsystems, chosen one by one with `--options` (any unambiguous prefix):

| Subsystem | Launches |
|---|---|
| `drivers` | `dome2 drivers.launch.py` |
| `slam` | `dome_nav robot.launch.py` (SLAM mapping; needs `--map_name`) |
| `nav2` | `dome_nav robot.launch.py` (Nav2) |
| `explorer` | `dome_nav robot.launch.py` (frontier exploration; needs `--map_name`) |
| `announcer` | `dome_nav robot.launch.py` (spoken navigation announcements) |
| `control` | `dome_control robot.launch.py` |
| `vision` | `dome_vision_ros robot.launch.py` |
| `semantic` | `dome_semantic robot.launch.py` (needs `--map_name`) |
| `voice` | `dome_voice robot.launch.py` |
| `foxglove` | `foxglove_bridge foxglove_bridge_launch.xml` (port 8765) |
| `battery` | `dome_telemetry robot.launch.py` |
| `pad` | `dome_pad robot.launch.py` (Yellow Pad: joy + teleop) |

`slam` and `semantic` both start with `s`, so use `sl` and `se`.

**Arguments for the subsystems.** `--map_name` and `--sim_time` are passed on to every included file that declares the same name, so one command runs a semantic-mapping session:

```bash
bl dome2 robot.launch.py --options "d b sl vi se" --map_name kitchen
```

`remote.launch.py` takes `--sim_time` the same way, for dome_viz.

**`viz` includes the page's drive arrows**, which publish `/cmd_vel`. The page has no login, so anyone who can open it can move the robot, and nothing arbitrates between it, the pad and Nav2. For view only, run `bl dome_viz remote.launch.py`.

## Environment variables

| Variable | Default | Values |
|---|---|---|
| `ANTHROPIC_API_KEY` | _(none)_ | Claude API key; `voice` on the remote computer won't start without it |
| `DOME_CAMERA` | `oak` | `oak` — OAK-D required |
| `ROBOFLOW_API_KEY` | _(none)_ | API key for Roboflow model download |

Config files are not chosen by environment variable ([`stack/config_conventions.md`](stack/config_conventions.md)).

## Prerequisites

- ROS 2 Kilted
- `better_launch` package in workspace
- `linorobot2_bringup` in workspace
- `foxglove_bridge` installed
- Hardware: ESP32 base at `/dev/esp32`, OAK-D camera (for vision)

## Stack commands

`make help` lists them. They act on every package in `stack/packages.yaml` (see [`stack/README.md`](stack/README.md)):

- `make clone`, `make pull`
- `make status-repos`: `CLEAN` or `DIRTY` per repo

## Build

```bash
cd ~/ros2_ws
colcon build --symlink-install --packages-select dome2
source install/setup.bash
```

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
| `config/dome3.urdf` | Robot URDF description |
| `config/ekf.yaml` | `robot_localization` EKF parameters (50 Hz, 2D mode) |

## License

MIT — see [LICENSE](LICENSE)
