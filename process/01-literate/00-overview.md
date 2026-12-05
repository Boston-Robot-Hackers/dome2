---
version: "2.1"
generated: "2026-12-04"
---

# dome2: Theory of Operation

## What This Package Is

`dome2` is the top-level orchestration package for DOME, a ROS 2 differential-drive robot with voice control, computer vision and autonomous navigation.

It holds **no nodes**. Its job is composition: deciding which subsystem packages start, on which computer, in which combination.

The packages that do the real work:

| Package | Responsibility |
|---------|---------------|
| `linorobot2_bringup` | Hardware drivers: micro-ROS bridge to the ESP32, EKF odometry fusion, lidar |
| `dome_nav` | SLAM, Nav2, frontier exploration and spoken navigation events: the `slam`, `nav2`, `explorer` and `announcer` subsystems |
| `dome_semantic` | The semantic map (the `semantic` subsystem) |
| `dome_control` | Behaviour manager, telemetry, spin survey |
| `dome_vision_ros` | OAK-D camera and object detection |
| `dome_voice` | Wake word, speech input and speech output; the LLM node on the remote computer |
| `foxglove_bridge` | WebSocket bridge on the robot, for a Foxglove client anywhere on the network |
| `dome_telemetry` | Battery telemetry |
| `dome_pad` | Yellow Pad gamepad: rosbridge and joystick teleop on the robot; button actions on the remote computer |
| `dome_viz` | Live map view with drive arrows, on the remote computer |

## The Two-Level Rule

Since F05 (2026-11), the whole stack follows one convention, written up in `stack/launch_conventions.md`:

- **A package's own launch file starts only that package's nodes.**
- **Only dome2 combines packages.**

So dome2 no longer has a wrapper file per subsystem. Its launchers point **straight at each package's `robot.launch.py`** (or `remote.launch.py`). The one launch file dome2 still owns is `drivers.launch.py`, because dome2 owns the driver configuration: the URDF and `ekf.yaml`.

## How to Read This Document

The chapters go from foundations to the top:

1. **Architecture** — better_launch, and how the pieces are wired
2. **Hardware bringup** — `drivers.launch.py`, the drivers everything else depends on
3. **Subsystems** — what each `LAUNCH_FILES` entry starts
4. **Orchestrators** — `robot.launch.py` and `remote.launch.py`: presets, options, and refusing what is doubtful
5. **Stack tools** — one git operation across every DOME repo

## Quickstart

Name a common run with `--preset`, and **type the same preset on both computers**. Each launcher starts its own half:

```bash
cd ~/ros2_ws && source install/setup.bash
bl dome2 robot.launch.py --preset "explore-split voice viz" --map_name kitchen    # on the robot
bl dome2 remote.launch.py --preset "explore-split voice viz" --map_name kitchen   # on the remote
```

Or choose subsystems one by one, by prefix:

```bash
bl dome2 robot.launch.py --options "d c f"     # drivers + control + Foxglove bridge
```

With no arguments, a launcher lists its presets and subsystems and starts nothing.

With the `foxglove` subsystem running, connect Foxglove to `ws://<robot-ip>:8765` to see the topics live.

## Key Design Decisions

- **Selection lives in one place.** Which subsystems run is decided by each launcher's table, the preset table and the operator's options, not by guards scattered through wrapper files. The old `DOME_MODE` variable is gone: the choice of computer is the choice of launcher.
- **Configuration lives in the subsystem.** Each package finds its own installed config with `bl.find` (`stack/config_conventions.md`). dome2 passes no config paths and reads no config-path environment variables.
- **A preset fixes where each node runs.** It holds a robot half and a remote half, so the same name on both computers starts each node once.
- **Doubt starts nothing.** An unknown name, an ambiguous prefix or a missing map name refuses the whole launch and lists what is allowed.
- **The environment selects nothing.** It holds secrets, such as `ANTHROPIC_API_KEY`, and a few machine-specific settings. The profile variables that used to choose subsystems are gone.
