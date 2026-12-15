---
version: "3.4"
generated: "2026-12-15"
covers: []
---

# dome2: Theory of Operation

## What This Package Is

`dome2` is the top-level orchestration package for DOME, a ROS 2 differential-drive robot with voice control, computer vision and autonomous navigation.

It holds **no nodes**. Its job is composition: deciding which packages start together, on which computer.

The packages that do the real work:

| Package | Responsibility |
|---------|---------------|
| `linorobot2_bringup` | Hardware drivers: micro-ROS bridge to the ESP32, EKF odometry fusion, lidar |
| `dome_telemetry` | Battery telemetry |
| `dome_nav` | SLAM, Nav2, frontier exploration and spoken navigation events |
| `dome_semantic` | The semantic map |
| `dome_control` | Behaviour manager, telemetry, spin survey |
| `dome_vision_ros` | OAK-D camera and object detection |
| `dome_voice` | Wake word, speech input and speech output; the LLM node on the remote computer |
| `dome_pad` | Yellow Pad gamepad: rosbridge and joystick teleop on the robot; button actions on the remote computer |
| `dome_viz` | Live map view with drive arrows, on the remote computer |
| `foxglove_bridge` | WebSocket bridge on the robot, for a Foxglove client anywhere on the network |

## The Two-Level Rule

The whole stack follows one convention, written up in `stack/launch_conventions.md`:

- **A package's own launch file starts only that package's nodes.**
- **Only dome2 combines packages.**

## One File per Activity

dome2 combines packages the conventional ROS 2 way: **a few fixed launch files, one per activity**. Each is a short list of includes.

| File | Computer | Starts |
|---|---|---|
| `base.launch.py` | robot | drivers, battery telemetry, pad driving |
| `explore.launch.py` | robot | slam, Nav2, explorer; optionally the camera's low-obstacle and floor-clutter marks |
| `navigate.launch.py` | robot | localization on a saved map, Nav2, camera |
| `semantic.launch.py` | robot | slam, vision, semantic map |
| `pad.launch.py` | robot | control, voice (for the pad's buttons) |
| `dev.launch.py` | robot | control, vision |
| `station.launch.py` | remote | map view, LLM node, pad buttons |
| `vm_sim.launch.py` | remote | the robot in Gazebo, slam, Nav2, explorer, and station |

There is **no selection language**, such as named presets or a list of subsystems to start. One would need a resolver, a validator and a table to keep in step. The operator picks a file instead.

```mermaid
graph LR
    boot["boot<br/>dome-base.service"] --> base["base.launch.py<br/>drivers + battery + pad driving"]
    base -.must be up.-> act["one activity:<br/>explore | navigate | semantic | dev"]
    base -.must be up.-> pad["pad.launch.py<br/>(may run beside<br/>explore, navigate or semantic)"]
    vm["remote computer"] --> station["station.launch.py"]
    vm -.or, on ROS domain 42.-> sim["vm_sim.launch.py<br/>Gazebo + nav + station"]
    sim --> station
```

**The simulation is the one file that stands for a whole robot.** `vm_sim.launch.py` replaces base and an activity with a Gazebo robot, then includes station. It runs on its own ROS domain, because the real robot on domain 0 obeys anything published there.

## How to Read This Document

The chapters go from foundations to the top:

1. **Architecture** — better_launch, and how the files are wired
2. **Base** — `drivers.launch.py`, `base.launch.py` and the boot service everything else depends on
3. **Package launch files** — what each include starts
4. **Activity files** — `explore`, `navigate`, `semantic`, `pad`, `dev`, `station`, and how a file refuses
5. **Stack tools** — one git operation across every DOME repo, and the check on who publishes `/cmd_vel`
6. **The simulation** — `vm_sim.launch.py`, its watchdog, and `dm sim`
7. **Start-up soak testing** — starting and stopping a part many times to count intermittent failures
8. **The Makefile** — the front door, `dm`, for running the robot

## Quickstart

`dm` is a shell function that runs dome2's Makefile from any directory (chapter 8). Each run command prints the `bl` line it runs.

On the robot, base first, in its own terminal or as the boot service. Then an activity:

```bash
dm base-log                    # robot: is base running? (Ctrl-C leaves it running)
dm explore MAP=kitchen         # robot, second terminal: slam, Nav2, the explorer
dm station                     # remote computer
dm explore-start               # robot: send the goal. THE ROBOT MOVES
```

Or the whole thing in simulation, on the remote computer:

```bash
dm sim WORLD=house MAP=house1     # terminal 1
dm sim-go                         # terminal 2
```

`dm help` lists every command and option for this computer. `bl dome2 <file> --help` lists a file's arguments. Booleans take a value: `--explorer False`.

With `--foxglove True`, connect Foxglove to `ws://<robot-ip>:8765` to see the topics live.

## Key Design Decisions

- **The file is the selection.** What runs together is written down once, as a list of includes, in a file whose name says what it is for.
- **Base runs once.** Only `base.launch.py` starts the drivers. It also starts the pad's driving, so the pad drives in every activity. An activity can be stopped and restarted without touching them, and two activities can't start them twice.
- **A required argument is checked before anything starts.** A file that needs `--map_name` refuses without it and includes nothing.
- **Configuration lives in the package.** Each package finds its own installed config with `bl.find` (`stack/config_conventions.md`). dome2 passes no config paths.
- **The computer is the operator's choice.** Each file is written for one computer and the README says which. Launch files don't check it; the Makefile does, through `DOME_MODE`, and refuses a robot target on the VM and the reverse.
- **The environment selects nothing.** It holds secrets, such as `ANTHROPIC_API_KEY`, and a few machine-specific settings.
