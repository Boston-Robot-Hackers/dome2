# Architecture Notes — dome2

## Environment

- Platform: Raspberry Pi, Linux 6.8.0-1057-raspi
- ROS 2 distro: **Kilted** on the robot (`/opt/ros/kilted`). Some package docs still say Jazzy.
- **`dm <target>` runs dome2's Makefile from any directory** (F16). It is a function in `~/rosutils/ros2_dome_bashrc.bash`, so only interactive shells have it. Anything else (a script, a service, an agent's shell) uses `make -C ~/ros2_ws/src/dome2 <target>`.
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

## The sim on the VM (2026-12-09)

Found while settling F06's `twist_mux` decision; the full run is in
`process/04-tasks/results/TF06-results.md`.

- **The sim has no velocity gate.** `twist_mux` runs in base, started by
  `drivers.launch.py`, which is robot-only. So in sim the map page's
  `/cmd_vel_page` and `/cmd_vel_stop` have **no subscriber at all**, and
  Nav2's collision monitor writes straight to `/cmd_vel`
  (`nav2_params_explore_sim.yaml`). F14's single-publisher guarantee is
  absent in sim. Started by hand, the mux carries the page's drive through
  correctly, so nothing is missing from dome_viz.
- **Gazebo's diff drive latches the last command.** A publisher that stops
  leaves the sim robot driving indefinitely; it took an explicit zero to
  halt it. The robot's base firmware expires commands, so this cannot happen
  there — **the sim needs its own watchdog.**
- **`twist_mux` defaults to `use_sim_time: False`.** Started plainly it
  reads the wall clock while its input timeouts are 0.5 s. Under sim it must
  be started with `True`.
- **dome_viz needs `--sim_time True` in sim.** Its bridge makes every scan
  wait for its transform (`bridge_node.py:27`), which cannot succeed on the
  wall clock against a `/clock` sim, while the latched map still draws.
  Suspected cause of a map page with no scan on it; not yet confirmed.
- **The `ros2` daemon is unreliable on the VM.** `ros2 lifecycle get` and
  `ros2 param get` answered `Node not found` for live nodes; the same calls
  with `--no-daemon --spin-time 8` worked. This is the opposite of the
  robot's rule under *Runtime gotchas* above.
- **Killing the launches leaves `gz sim` running.** `gz sim server` and
  `gz sim gui` survive. Check `pgrep -af "gz sim"` before restarting.
- **Installed on the VM:** `twist_mux` 4.5.0 (apt, 2026-12-09, by hand —
  no launch file starts it). `topic_tools` is not installed.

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
- **The Pi needs `ros-kilted-twist-mux`** (apt). Without it base fails to
  start, drivers included.
