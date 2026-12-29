# dome2 — Spec

dome2 is the hub for the DOME software stack. It is checked out and built
on both the robot and the remote computer.

## Scope

- **Launch orchestration.** A few fixed launch files, one per activity
  (F13): `explore`, `semantic`, `pad` and `dev` on the robot, `station` on
  the remote computer. Each is a plain list of includes with boolean
  arguments for its optional parts. There are no presets, options or
  selection file. No robot logic lives here.
- **Arguments are declared where they are used.** A file that needs
  `--map_name` checks it before it includes anything, and starts nothing
  without it.
- **Base is a boot service.** `base.launch.py` (drivers, battery, the
  pad's driving, the mission node and speech output, F18) is run on the robot
  by a systemd unit kept in this repo.
  No other launch file starts what base starts. The pad drives in every
  activity.
- **The robot can always speak; it listens only when asked to.** Base runs
  `speech_output` and the mission node, which acts on every `/intent`, so the
  pad's Status button works whenever base is up (`pad_buttons` starts with the
  pad's driving). `voice_input` starts from
  `pad.launch.py`.
- **Base runs `twist_mux`, the only publisher of `/cmd_vel`** (F14). DOME
  nodes publish velocity on their own `/cmd_vel_<source>` topic, never on
  `/cmd_vel`. While `/stop` is true, only the stop's zeros get through.
- **Global vs package launch files.** A DOME package's launch files start
  only its own nodes, plus any outside (non-DOME) packages they need. They
  never include another DOME package. Anything that combines DOME packages
  is *global* and lives in dome2. That includes the **simulation** of the
  DOME stack. dome2 also owns `drivers.launch.py`, because it owns the
  driver bringup. The rules are in `stack/launch_conventions.md`.
- **Where a file is run is the operator's choice.** Each activity file is
  written for one computer, and the README says which. With `bl` by hand,
  dome2 does not check it; a `dm` run target does (below).
- **Stack registry.** `stack/packages.yaml` lists every DOME package, its
  repo, and where it runs (`robot`, `remote` or `both`).
- **Cross-package operations.** Tools that act on every package in the
  registry, on either computer: `dm pull`, `dm status-repos` and
  `dm backlog`. `pull` also clones a package that is missing. `pull` and `status-repos` also
  cover `~/rosutils`, the shared shell setup, which is not a DOME package.
- **One entry point** (F16, F20). Every normal run starts with
  `dm <target>`, and `dm help` lists them. `dm`, a shell function in
  `~/rosutils/ros2_dome_bashrc.bash`, runs dome2's Makefile from any
  directory.
  - **Run targets:** `explore`, `explore-start`, `semantic`, `slam`, `discover` and `nav2` on the robot (F21: `nav2` drives on a saved map, found by slam_toolbox's localization, with goals from rviz2 and a reminder to set the pose; `slam` is `explore.launch.py` with no explorer and the camera on; `explore`, `slam`, `discover` and `nav2` start the camera with its can/cup detector off, F28; F26: `discover` is `slam` plus dome_semantic's label-free discovery, naming its objects through a model server it starts, which sends object crops to Roboflow (`NAMES=0` does not), and keeping the run in `~/.dome/discovery_runs/<MAP>`; `save-map`, on either computer, saves its map and reports how the save ended); `station`,
    `sim`, `sim-go`, `replay` and `rviz` (dome2's rviz config) on the VM. Each launch target is one `bl`
    line, echoed before it runs. The launch files still work with `bl`.
  - **A target refuses, with one line, and starts nothing** when an option is
    unknown to it, a required option is missing, or it is on the wrong
    computer. The computer is `DOME_MODE` (`robot` or `remote`), set by
    `~/rosutils`.
- **Stack backlog** (F15, F25). `stack/backlog-rank.md` is the user's
  priority list of future features across the DOME packages, kept by hand:
  at most ten, and no issues. `make backlog` prints it, then every other
  open feature in every registered package. Issues are technical debt; each
  package lists its own in its `current.md`, and the backlog does not print
  them. It only reads, and nothing it prints is stored.
- **Stack-wide knowledge.** `stack/` holds docs about the whole stack, robot
  and remote. `stack/README.md` is the entry point for agents asked for an
  architectural critique.
- Subsystem launches skip cleanly when hardware is absent.

## Registered packages

| Package | Runs on | Role |
|---|---|---|
| dome2 | both | Stack hub: launchers, registry, cross-package tools, stack docs |
| dome_common | both | Plain Python that two or more packages need: `dome_home()`, safe file writing. No ROS, no DOME dependency |
| dome_control | robot | CLI, intent routing, robot movement, behavior manager |
| dome_mission | robot | Mission sequencing; owns `/intent` and composes nav primitives |
| dome_mission_msgs | both | `Intent` message (`/intent`), published by dome_voice and dome_pad, handled by dome_mission |
| dome_nav | both | SLAM, map persistence, localization, Nav2 configuration, exploration; the explorer and slam can run on the remote |
| dome_nav_msgs | both | `ExploreArea` action |
| dome_pad | both | Yellow Pad gamepad: firmware, rosbridge, teleop and button actions on the robot |
| dome_semantic | both | Semantic map: confirmed object targets in the `map` frame |
| dome_semantic_msgs | both | `SemanticTarget` / `SemanticTargetArray` messages |
| dome_telemetry | robot | Stack telemetry: battery node; planned shared library, sampler and `domelog` analyzer (then needed on both) |
| dome_telemetry_msgs | both | `BatteryStats` / `OakStats` messages |
| dome_vision | robot | OAK-D object detection and its ROS bridge |
| dome_viz | remote | Read-only web view of the map as it is built |
| dome_voice | both | Wake word, STT, intent mapping, speech output on the robot; the LLM node (Whisper, Claude) on the remote |
| dome_voice_msgs | both | `Announcement` message (`/announcement`), shared by dome_control, dome_voice and dome_nav |

dome2 also launches non-DOME packages: `linorobot2_bringup` (base driver and
EKF) and `foxglove_bridge`. They are not in the registry.

## Key ROS interfaces

See `stack/dome_developer_onboarding.md` for the full topic, service and
message reference.
