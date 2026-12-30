# Architecture Notes — dome2

## Environment

- Platform: Raspberry Pi, Linux 6.8.0-1057-raspi
- ROS 2 distro: **Kilted** on the robot (`/opt/ros/kilted`). Some package docs still say Jazzy.
- **`dm <target>` runs dome2's Makefile from any directory** (F16). It is a function in `~/rosutils/ros2_dome_bashrc.bash`, so only interactive shells have it. Anything else (a script, a service, an agent's shell) uses `make -C ~/ros2_ws/src/dome2 <target>`, with `DOME_MODE=robot` or `remote` set: a run target refuses without it (F20).
- **A misspelt name inside `ARGS="..."` is not caught.** better_launch accepts unknown arguments, so the launch starts without it (read from its settings, F20). make checks only its own options.
- **Shell env comes from `~/rosutils/`**, not `.bashrc` itself. `.bashrc` sources `ros2_robot_bashrc.bash`, which sources `ros2_dome_bashrc.bash`, where the `DOME_*` variables are exported. That repo is shared with the remote computers. **None of it sources the workspace**: the `cw` alias does (`cd ~/ros2_ws; source install/setup.bash`). Anything run without a terminal, such as the base service, must source `install/setup.bash` itself or `bl` is not found.
- **tmux keeps removed variables alive.** New panes inherit the tmux server's copy of the environment, so a deleted export survives until `tmux set-environment -g -u NAME` or `tmux kill-server` (found 2026-11-19, retiring `DOME_VISION_CONFIG`).

## A pull that adds a dependency needs `rosdep install` (2026-12-05)

F14 added `twist_mux` to `package.xml`, but the Pi didn't have it: base started without it and nothing could drive. After a pull, run `rosdep install --from-paths src --ignore-src -y` from `~/ros2_ws` before rebuilding and `make base-restart`. Base's journal names the missing package (`PackageNotFoundError`).

**This workspace needs `-r`** (2026-12-08): two keys have no definition —
`dome_vision`, a plain library, and `gazebo_ros_pkgs` in linorobot2 — so
without `-r` the whole install aborts on them.

## Build with plain `colcon build` (2026-12-05)

**Never `--symlink-install`** (the user's choice, 2026-12-05; it replaces the 2026-11-19 rule). Every edit, `config/` included, needs a rebuild before it runs (`stack/config_conventions.md`).

- Forget the rebuild and the installed copy goes stale. `roboflow_oak.yaml` kept `nn_threads: 1` for an hour after the source said 2.
- On 2026-12-05 no DOME package on the Pi was symlink-built: the only symlinks under `install/` were micro_ros_agent's.
- A package once built with `--symlink-install` should have its `build/<pkg>` and `install/<pkg>` removed before its first plain build.

## Runtime gotchas (found 2026-11-17)

- **Use the ROS daemon for checks.** `ros2 node list --no-daemon` returned a
  different subset of nodes each time. After `ros2 daemon stop; ros2 daemon
  start`, the list was complete and stable.
- **`slam_toolbox` is a lifecycle node on Kilted** (2.9.0). Its launch file
  can fail to activate it; see `dome_nav` I13. Check with `ros2 lifecycle
  get /slam_toolbox`.
- **`foxglove_bridge` 3.4.1 speaks only `foxglove.sdk.v1`.** Older clients
  can't connect.
- **Kilted's rclpy raises `ExternalShutdownException` from `spin`** when a
  launch is stopped. Every node `main()` must catch it with
  `KeyboardInterrupt`, then `destroy_node()` and `rclpy.try_shutdown()`.
- **ALSA lists `seeed2micvoicec` even with the voice board removed**, so it
  can't be used to detect the board.

## viz through dome2 (2026-12-04)

- **Only one dome_viz can run per machine.** It holds port 8080. If one was
  started directly, dome2's `bridge_node` exits with "address already in use"
  and the rest of the launch carries on. Run `make stop` in dome_viz first.
- **The drive arrows are on only through dome2** (`station.launch.py`) or dome_viz's `make drive`. `make view` leaves them off. Intended.

## The sim on the VM (F06, updated 2026-12-10)

Runs and measurements are in `process/04-tasks/results/TF06-results.md`.

- **Run it with `dm sim WORLD=house MAP=house1`, then `dm sim-go`.**
  Both set `ROS_DOMAIN_ID=42`; the robot is on 0 and anything there can
  drive it. `vm_sim.launch.py` refuses domain 0. gz transport ignores the
  ROS domain, so two sims on one VM still collide ("Another world of the
  same name is running").
- **Headless by default.** The software-rendered Gazebo window took ~460 %
  CPU and starved Nav2 until its heartbeat failed. `GUI=1` shows it anyway.
- **The sim has its own `twist_mux` and `sim_cmd_watchdog`.** Gazebo's diff
  drive latches the last command; the watchdog relays `/cmd_vel` to
  `/cmd_vel_base` and sends zero after 200 ms, as the base firmware does.
  The mux needs `use_sim_time: True`.
- **Nav2's `docking_server` also publishes `/cmd_vel`**, idle, because
  upstream's `navigation_launch.py` loads it with no remap. `check-cmd-vel`
  allows it; we keep upstream's launch rather than copy it.
- **better_launch passes the *top-level* file's arguments, defaults
  included, to every include** (`wrapper.py:325`, `launcher.py:2220`), not
  the including file's. A file that may be included by another must pass
  what its own includes need explicitly; `pass_launch_func_args=False`
  stops the pass-through.
- **`ros2 action list` can't say whether the sim is up.** Through the
  daemon it lists a stopped sim's action for a while; with `--no-daemon` it
  returns before discovery. Ask the server: `dome2/explore_start.py`.
- **SIGINT to a headless `bl` orphans its nodes** (each runs in its own
  session). Stop them by PID; Ctrl-C in an interactive `bl` is fine.
- **dome_viz's `--replay True`, not `--sim_time`, turns the page's arrows
  off.** Sim time alone means the Gazebo sim, which has a robot.

## Key design decisions

- Intent as JSON in `std_msgs/String` — easy to debug, weakly typed. Candidate for custom `Intent.msg` once schema stabilizes.
- Movement helpers block — acceptable for CLI experiments, risky inside ROS callbacks or autonomous behaviors.
- Behavior manager dispatches to handler objects — keep it thin, add handlers not branches.

## Known risks

- Some docs describe planned architecture not yet implemented (action servers, safety monitor).
- `dome_control` vs `control` naming inconsistency in older docs — `dome_control` is correct.
- Vision-control coupling must stay at ROS interface level (topics/services), not cross-package imports.

- **Stale colcon cache after a repo move:** a package that moved repos can leave `build/<pkg>` pointing at its old source folder (seen with `dome_telemetry_msgs`, moved out of `dome_vision`). Delete `build/<pkg>` and `install/<pkg>`, then rebuild.

- **colcon keeps deleted or renamed files in `install/`.** After a launch
  file is removed from source, `bl <pkg> <old name>` still runs the
  installed copy. Delete it from `install/<pkg>/share/<pkg>/launch/`, or
  rebuild clean.

## Sibling packages

`dome_control`, `dome_voice`, `dome_vision`, `dome_nav` all live under `~/ros2_ws/src/`.

## The velocity gate (F14)

- **Only twist_mux publishes `/cmd_vel`.** It runs in base, configured by
  `config/twist_mux.yaml`. Sources publish `/cmd_vel_pad`, `/cmd_vel_page`,
  `/cmd_vel_control`, `/cmd_vel_nav2`; the stop's zeros come on
  `/cmd_vel_stop`; `/stop` (`std_msgs/Bool`) is the lock.
- **Release from a terminal:** `ros2 topic pub --once /stop std_msgs/msg/Bool "{data: false}"`.
- **twist_mux sends no zero when the lock turns on**, and **a restarted
  twist_mux starts unlocked**: the map page's bridge sends the zeros and
  republishes `/stop` once a second while stopped.
- **The base stops by itself when `/cmd_vel` falls silent** (measured
  2026-12-30). The firmware zeroes the motors once no command has come for
  200 ms (`~/linorobot2_hardware/firmware/src/firmware.cpp:202`). In one
  in-place turn at 0.3 rad/s through `/cmd_vel_control`, ended with no zero
  sent, `/odom/unfiltered` held full rate for about 380 ms and read zero
  512 ms after the last command. So a source that dies costs about half a
  second of travel; the stop's zeros skip the 200 ms wait. Not measured: a
  straight run, a higher speed, or how fast the base stops on a zero. The probe is
  `~/ros2_ws/review/probes/r6_cmd_timeout.py`. **This is the one place that
  says it**; older files that say the base keeps its last command are wrong
  for the real robot (only Gazebo's diff drive does that).
- **The Pi needs `ros-kilted-twist-mux`** (apt). Without it base fails to
  start, drivers included.

## Shared code and the Makefile (F23)

- **`dome_common` is for code two or more packages already use.** Plain Python, no
  ROS, no DOME import. Every path under `~/.dome` starts from its `dome_home()`.
- **The Makefile holds no logic.** A target names a launch file or a program in
  `dome2/` and passes its options on.
- **`dm` runs dome2's programs from the source folder**, but `dome_common` from
  `install/`, so `dome_common` must be built.
- **A program that publishes velocity must send zeros itself when it ends.** rclpy's
  own signal handling closes the publisher first; `drive_pattern` turns it off.

## Tests and builds

- **After a pull that touches messages, the VM builds:** `colcon build
  --packages-select dome_mission_msgs dome_voice dome_pad dome_common dome_nav
  dome_semantic dome_mission dome_vision dome_vision_ros dome2`.
- **`uv` isn't installed on the Pi or the VM**, so `/checkpoint`'s `uv run` steps
  fail there. Use `/usr/bin/python3 -m pytest`. For ruff, use `~/.local/bin/ruff`
  on the VM and `~/ros2_ws/src/dome_vision/.ruff-venv/bin/ruff` on the Pi.
- **Node tests can reach a running stack.** A test that builds a real node finds
  live action servers and sends them real goals: on 2026-12-17 dome_mission's
  tests started an exploration on the robot. dome_mission's `test/conftest.py`
  sets `ROS_AUTOMATIC_DISCOVERY_RANGE=OFF`; the other packages are unchecked.
- **The Mac's test run** has 23 failures from stale checkouts next to dome2. Run
  the suite on the VM after `make pull`.
- **A deleted message leaves stale type support behind.** After a `.msg` moves
  out of a package, an incremental build keeps the old generated files and every
  message of that package fails to import. Remove the package's `build/` and
  `install/` dirs and rebuild (dome_control, 2026-12-05).
- **A plain `colcon build` never removes an installed file**, so a deleted launch
  file stays launchable until the package's `install/` directory is cleared.
- **An unexplained sighting, no issue file:** on 2026-12-03 `/explore_manager_node`
  was listed 9 times with no explorer on the VM. If it returns, run
  `pgrep -af explore` on the Pi.
