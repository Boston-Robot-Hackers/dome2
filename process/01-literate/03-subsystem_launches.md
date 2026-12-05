---
version: "2.2"
generated: "2026-12-04"
---

# Subsystems: What Each Entry Starts

## No more wrappers

Until 2026-11-19, dome2 had a thin wrapper file per subsystem: `dome_control.launch.py`, `dome_vision.launch.py`, `dome_voice.launch.py` and `foxglove.launch.py`. Each did little more than `bl.include(...)` another package's file. Some also read `DOME_MODE`.

F05 deleted all four. **`robot.launch.py`'s table now names the package files directly:**

```python
LAUNCH_FILES = {
    "drivers": ("dome2", "drivers.launch.py"),
    "slam": ("dome_nav", "robot.launch.py", {"unit": "slam"}),
    "nav2": ("dome_nav", "robot.launch.py", {"unit": "nav2"}),
    "explorer": ("dome_nav", "robot.launch.py", {"unit": "explorer"}),
    "announcer": ("dome_nav", "robot.launch.py", {"unit": "announcer"}),
    "control": ("dome_control", "robot.launch.py"),
    "vision": ("dome_vision_ros", "robot.launch.py"),
    "semantic": ("dome_semantic", "robot.launch.py"),
    "voice": ("dome_voice", "robot.launch.py"),
    "foxglove": ("foxglove_bridge", "foxglove_bridge_launch.xml"),
    "battery": ("dome_telemetry", "robot.launch.py"),
    "pad": ("dome_pad", "robot.launch.py"),
}
```

### Why the wrappers went

- **They added a hop and nothing else.** Reading a wrapper told you nothing the table couldn't.
- **They hid mode logic.** `DOME_MODE` checks were spread over several files. With one table per computer, the check isn't needed.
- **They made each package's file name a second time.** Every rename had to be made twice.

## What each subsystem starts

The robot's table:

| Subsystem | Starts | Config |
|---|---|---|
| `drivers` | `linorobot2_bringup`: micro-ROS agent, EKF, `robot_state_publisher`, and the lidar driver if `LINOROBOT2_LASER_SENSOR` is set (chapter 2) | `dome3.urdf`, `ekf.yaml` in dome2 |
| `slam` | dome_nav unit: `slam_toolbox` plus `slam_manager`, which saves and resumes the map. Also offered on the remote | `mapper_params_online_async.yaml` in dome_nav |
| `nav2` | dome_nav unit: upstream Nav2 `navigation_launch.py`, whole, its servers composed into one process. Robot only (it includes the safety stop) | `nav2_params_explore_real.yaml` in dome_nav |
| `explorer` | dome_nav unit: `explorer_manager_node`, idle until an `ExploreArea` goal. Also offered on the remote | params in `dome_nav/launch_units.py` |
| `announcer` | dome_nav unit: `event_announcer`, which speaks navigation events through `voice`'s `speech_output` | none |
| `control` | `behavior_manager`, `telemetry`, `spin_survey` | `spin_survey.yaml` in dome_control |
| `vision` | `dome_vision`, a lifecycle node driven to `active` | `roboflow_oak.yaml` in dome_vision_ros |
| `semantic` | `semantic_map_node` | `semantic_map.yaml`, `class_profiles.yaml` in dome_semantic |
| `voice` | `voice_input`, `speech_output` | `voice.yaml` in dome_voice |
| `foxglove` | the Foxglove WebSocket bridge, on port 8765 | the bridge's defaults |
| `battery` | `battery_telemetry`, which reads the UPS and publishes `/telemetry/battery` | none passed |
| `pad` | Yellow Pad driving: rosbridge (port 9090), `teleop_twist_joy`, `joy_watchdog` | `pad.yaml` in dome_pad |

**Each package finds its own config** with `bl.find`, per `stack/config_conventions.md`. dome2 passes none of these paths.

The remote computer's table is shorter:

| Subsystem | Starts | Config |
|---|---|---|
| `viz` | dome_viz's `bridge_node`: the map page on port 8080, with its drive arrows turned on | `bridge.yaml` in dome_viz |
| `voice` | `llm_node`: Whisper and Claude. Needs `ANTHROPIC_API_KEY` | `llm_persona.md` in dome_voice |
| `pad` | `pad_buttons`, which turns the pad's key presses into questions and commands | none |
| `slam`, `explorer` | the same dome_nav units as on the robot | as on the robot |

### Entries worth a note

- **`pad` keeps driving on the robot.** The pad reaches rosbridge over Wi-Fi, and everything from there to `/cmd_vel` runs on the Pi. If the pad goes quiet with a button held, `joy_watchdog` publishes a release, so a lost link stops the robot.
- **`viz` can move the robot.** dome2 passes `teleop: True`, and the page has no login. For a view-only page, run `bl dome_viz remote.launch.py`.
- **`explorer` does nothing until asked.** It waits for a goal on the `/explore_area` action.
- **`foxglove` includes the bridge's XML launch file directly.** The old wrapper passed `port="8765"`, which is the bridge's own default, so nothing is lost.
- **`control` includes `spin_survey`.** It sits idle until something calls `/survey/start`; dome_control's command-line `survey` command is the only caller. It can still publish `/cmd_vel` once started, like any controller.

## Selecting them

A **preset** names a common run, and **options** name subsystems by unambiguous prefix (chapter 4):

```bash
bl dome2 robot.launch.py --preset dev           # drivers + control + vision
bl dome2 robot.launch.py --options "d vi"       # drivers + vision
bl dome2 robot.launch.py --preset dev --options "b"                # a preset plus battery
bl dome2 robot.launch.py --preset semantic --map_name kitchen      # semantic mapping
```

`slam`, `explorer` and `semantic` need `--map_name`, and dome2 refuses the launch without it. It doesn't pass the name on explicitly: better_launch hands the launcher's arguments to every included file that declares the same name.

Each package's file also runs on its own, which is the fastest way to test one subsystem:

```bash
bl dome_vision_ros robot.launch.py --depth false
```

## Observations

1. **One file per package is now the only way in.** Variants (raw images, experiment setups) are arguments of that file, not extra files.
2. **Only `--sim_time` and `--map_name` pass through.** `bl dome2 robot.launch.py` still can't set `--depth false` for vision; that would need `depth` declared on the launcher.
3. **`slam` can stall in `inactive`** on Kilted (dome_nav I13). dome2 can't see that from outside; check with `ros2 lifecycle get /slam_toolbox`.
4. **Startup isn't sequenced.** Every selected subsystem starts at once, so the OAK's highest current draw coincides with every other node's startup (dome_vision I02).
