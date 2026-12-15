---
version: "3.5"
generated: "2026-12-15"
covers: []
---

# Package Launch Files: What Each Include Starts

## Straight to the Package

dome2's files contain only `bl.include` lines, with one exception: `drivers.launch.py` starts `twist_mux` itself (chapter 2). This chapter is the other end of those lines: what each package's launch file starts.

**Every include points directly at a package file.** dome2 has no wrapper file per package, because a wrapper:

- **adds a hop and nothing else;**
- **hides mode logic** in several places;
- **repeats the package's file name**, so every rename has to be made twice.

## On the Robot

| Include | Starts | Config | Used by |
|---|---|---|---|
| `dome2 drivers.launch.py` | `linorobot2_bringup`: micro-ROS agent, EKF, `robot_state_publisher`, and the lidar driver if `LINOROBOT2_LASER_SENSOR` is set. Also `twist_mux`, the only publisher of `/cmd_vel` (chapter 2) | `dome3.urdf`, `ekf.yaml`, `twist_mux.yaml` in dome2 | `base` |
| `dome_telemetry robot` | `battery_telemetry`, which reads the UPS and publishes `/telemetry/battery` | none passed | `base` |
| `dome_nav robot`, `unit="slam"` | `slam_toolbox` plus `slam_manager`, which saves and resumes the map | `mapper_params_online_async.yaml` in dome_nav | `explore`, `semantic` |
| `dome_nav robot`, `unit="slam_localize"` | `slam_toolbox` in localization mode on a saved map, which it never changes; no `slam_manager` | a merged copy of the slam params | `navigate` |
| `dome_nav robot`, `unit="nav2"` | upstream Nav2 `navigation_launch.py`, whole, its servers composed into one process. Robot only: it includes the safety stop. Its velocity goes out on `/cmd_vel_nav2` | `nav2_params_explore_real.yaml` in dome_nav; with `goals="person"`, a copy with tighter goal tolerances | `explore`, `navigate` |
| `dome_nav robot`, `unit="explorer"` | `explorer_manager_node`, idle until an `ExploreArea` goal | params in `dome_nav/launch_units.py` | `explore` |
| `dome_nav robot`, `unit="announcer"` | `event_announcer`, which speaks navigation events through `speech_output` | none | `--voice True` |
| `dome_nav robot`, `unit="depth_cloud"` | `depth_cloud_node`: points from the camera's small depth image, so Nav2 can mark low obstacles the lidar misses (needs the camera, `dome_vision_ros`) | none passed | `--low_obstacles True` on `explore`, `navigate` |
| `dome_nav robot`, `unit="floor_clutter"` | `floor_clutter_node`: points for flat clutter on the floor just ahead, from the colour image (needs the camera) | none passed | `--floor_clutter True` on `explore`, `navigate` |
| `dome_control robot` | `behavior_manager`, `telemetry`, `spin_survey` | `spin_survey.yaml` in dome_control | `pad`, `dev` |
| `dome_vision_ros robot` | `dome_vision`, a lifecycle node driven to `active` | `roboflow_oak.yaml` in dome_vision_ros | `navigate`, `semantic`, `dev`; `explore` with `--camera`, `--low_obstacles` or `--floor_clutter` |
| `dome_semantic robot` | `semantic_map_node` | `semantic_map.yaml`, `class_profiles.yaml` in dome_semantic | `semantic` |
| `dome_voice robot` | `voice_input`, `speech_output` | `voice.yaml` in dome_voice | `pad`, `--voice True` |
| `dome_pad robot` | Yellow Pad driving: rosbridge (port 9090), `teleop_twist_joy`, `joy_watchdog` | `pad.yaml` in dome_pad | `base` |
| `foxglove_bridge` XML | the Foxglove WebSocket bridge, on port 8765 | the bridge's defaults | `--foxglove True` |

**Each package finds its own config** with `bl.find`, per `stack/config_conventions.md`. dome2 passes none of these paths.

### Who may move the robot

No package publishes `/cmd_vel`. Each one that can drive publishes its own input to the twist_mux that base starts:

| Package | Publishes | Priority |
|---|---|---|
| dome_viz (stop control) | `/cmd_vel_stop`, and the `/stop` lock | 255, lock 200 |
| dome_pad | `/cmd_vel_pad` | 100 |
| dome_viz (page arrows) | `/cmd_vel_page` | 90 |
| dome_control | `/cmd_vel_control` | 50 |
| dome_nav (Nav2) | `/cmd_vel_nav2` | 10 |

The topic names are set inside each package (a remap in dome_pad's launch file, a constant in dome_control and dome_viz, a parameter in dome_nav's Nav2 config). dome2 owns only the list of inputs, in `config/twist_mux.yaml`.

## On the Remote Computer

| Include | Starts | Config | Used by |
|---|---|---|---|
| `dome_viz remote`, `teleop=True`, `sim_time` | `bridge_node`: the map page on port 8080, with its drive arrows turned on. Off only with `--replay True` (a bag), not on sim time | `bridge.yaml` in dome_viz | `station` |
| `dome_voice remote` | `llm_node`: Whisper and Claude. Needs `ANTHROPIC_API_KEY` | `llm_persona.md` in dome_voice | `station` |
| `dome_pad remote` | `pad_buttons`, which turns the pad's key presses into questions and commands | none | `station` |
| `dome_nav remote`, `unit="explorer"`, `map_name`, `sim_time` | the same explorer as on the robot | as on the robot | `station --explorer True` |

## One File, Several Pieces

dome_nav is the one package whose file is included more than once. Its `robot.launch.py` starts **one unit per include**, chosen by a `unit` argument:

```python
bl.include("dome_nav", "robot.launch.py", unit="slam")
bl.include("dome_nav", "robot.launch.py", **nav2_args)
if explorer:
    bl.include("dome_nav", "robot.launch.py", unit="explorer")
```

The unit is the smallest thing that can be *placed*: slam and Nav2 on the robot, the explorer on either computer. `nav2_args` holds `unit="nav2"`, and `goals="person"` when a person sends the goals. Because the units are separate includes, `explore.launch.py` can leave one out with an `if`, which is all "run the explorer on the remote computer" amounts to.

## Which Activities Overlap

Two files that include the same piece must not run together on one computer. Reading the *Used by* column gives the pairs:

```mermaid
graph LR
    explore ---|slam| semantic
    explore ---|"slam, Nav2"| navigate
    navigate ---|"slam, vision"| semantic
    navigate ---|vision| dev
    semantic ---|vision| dev
    dev ---|control| pad
    pad -.->|no shared piece| explore
    pad -.->|no shared piece| semantic
    pad -.->|no shared piece| navigate
```

- **Solid lines are conflicts.** `explore`, `navigate` and `semantic` all start a slam_toolbox; `explore` and `navigate` both start Nav2; `navigate`, `semantic` and `dev` all start vision; `dev` and `pad` both start control.
- **`explore` with `--camera`, `--low_obstacles` or `--floor_clutter` also starts vision**, so with any of them it overlaps `semantic` and `dev` as well. The diagram shows the plain `explore`; `dm explore` passes `--low_obstacles True` unless told `LOW=0`.
- **`pad` may run beside `explore`, `navigate` or `semantic`.** That is how the pad's Status and Joke buttons work while the robot maps. The one catch is `--voice True`: `pad` already starts `dome_voice`, so leave it off the other file.

Nothing enforces this. It is written in the README.

## Pieces Worth a Note

- **The pad keeps driving on the robot.** The pad reaches rosbridge over Wi-Fi, and everything from there through twist_mux to `/cmd_vel` runs on the Pi. If the pad goes quiet with a button held, `joy_watchdog` publishes a release, so a lost link stops the robot.
- **The map view can move the robot, and stop it.** `station.launch.py` passes `teleop=True`, and the page has no login. Its Stop sets the `/stop` lock, which halts every source, the pad included. For a view-only page, run `bl dome_viz remote.launch.py`. The arrows also work against the Gazebo sim (chapter 6): dome_viz turns them off only for a bag replay, which says `--replay True`.
- **The explorer does nothing until asked.** It waits for a goal on the `/explore_area` action.
- **`semantic` has no way to move.** It starts slam, vision and the semantic map, but no Nav2 and no teleop. Drive with the map view's arrows or the pad, which drives in every activity.
- **Control includes `spin_survey`.** It sits idle until something calls `/survey/start`, and publishes `/cmd_vel_control` once started, so it too is behind the stop.
- **The pad's Joke key needs the LLM node**, which is why `station.launch.py` starts both by default.

Each package's file also runs on its own, which is the fastest way to test one piece:

```bash
bl dome_vision_ros robot.launch.py --depth false
bl dome_nav robot.launch.py --map_name test        # slam alone: teleop mapping
```

## Observations

1. **Package arguments stop at dome2.** `explore.launch.py` can't set dome_nav's `--max_explore_radius` or `--log_level`, and `dev.launch.py` can't set vision's `--depth`. Each would be one more declared argument on the dome2 file.
2. **There is no slam-only dome2 file.** Teleop mapping without Nav2 is `bl dome_nav robot.launch.py` after base.
3. **dome2 can't see whether an include came up.** slam_toolbox is a lifecycle node, so it can be running and still `inactive`; `ros2 lifecycle get /slam_toolbox` tells.
4. **Startup isn't sequenced.** Everything a file includes starts at once, so the OAK's highest current draw coincides with every other node's startup. Base being up beforehand keeps its own share out of that surge.
5. **The announcer is a separate node only to speak.** It could live in dome_nav's event emitter, which would remove an include and an option.
