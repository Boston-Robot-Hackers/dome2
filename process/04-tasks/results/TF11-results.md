# TF11 results

Run results and measurements for `TF11-launch-presets.md`, by step.

## TF11.10 — Verify on the robot and the VM

### Results so far (Pi, 2026-12-02, after a rebuild)

- `bl dome2 robot.launch.py --preset bogus`: **refused.** Printed "Preset
  'bogus' is unknown", the activities, the services and the 12 robot
  subsystems, then "Shutdown requested: nothing launched".
- `bl dome2 robot.launch.py --options "zz v"`: **refused**, same shutdown.
  (Run without the `d` of demo step 2, so that nothing could start even if
  the check had been wrong.)
- Both were run from a non-terminal shell. Still to do, by the operator in a
  real terminal: demo steps 2 to 5 and the services-in-their-own-launch run.

### Operator runs in a real terminal (Pi, 2026-12-03)

- **Demo step 2, `--options "d zz v"`: refused.** Reported "Option 'zz' is
  unknown" and "Option 'v' is ambiguous: matches vision, voice" together,
  then the presets and the 12 subsystems, then "Shutdown requested: nothing
  launched". Drivers did not start.
- **Finding:** the error prints *before* better_launch's start banner
  (about 30 lines), so it scrolls out of view. The last thing on screen is
  only "nothing launched".
- **Demo step 3, `--preset explore` with no map name: refused.** Printed
  "slam, explorer need --map_name <name>", then "Shutdown requested: nothing
  launched". Same finding: the error is above the banner.
- **Fix for the finding (b6fabf6), re-run on the Pi 2026-12-03:**
  `--preset bogus` now shows the reason below the banner, boxed in stars.
  The operator confirmed it worked.

### Robot run, observed from the VM (2026-12-03, about 19:40)

Operator heard "map saved" and "exploring". `ros2 node list --no-daemon
--spin-time 12` from the VM showed:

- **Up, as expected for the robot half:** drivers (`gendrv`, `ld19`,
  `ekf_filter_node`, `robot_state_publisher`), `slam_toolbox` and
  `slam_manager`, the Nav2 servers, `voice_input`, `speech_output`,
  `event_announcer`.
- **So voice does run on the Pi**; the "runtime missing" blocker is stale.
- **Open: `/explore_manager_node` is listed 9 times** (ROS warns of shared
  names), and no explorer process runs on the VM. Where it runs, and
  whether it is one node or several, is not yet known.
- **The VM half was not this preset run:** the VM ran only dome_viz's own
  `remote.launch.py --teleop True` (no dome2 launcher, no explorer, no LLM
  node). An `/rviz` node was also in the graph.
- **Robot command confirmed by the operator:** `--preset "explore-split
  voice viz" --map_name f11`. The robot talked but did not move.
- **Why it did not move (checked from the VM):** `/explore_area` had 0
  action servers and 0 clients, and `/explore/status` had 0 publishers, so
  no working explorer was running; the VM half of the preset had not been
  started. The `/cmd_vel` chain was intact (`controller_server` →
  `velocity_smoother` → `collision_monitor` → `gendrv`). The 9
  `/explore_manager_node` listings are still unexplained.
