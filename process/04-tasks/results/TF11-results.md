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

### VM half and the split run (VM, 2026-12-04)

Robot half up on the Pi: 33 nodes seen from the VM, each listed once. The VM
commands were run from a non-terminal shell.

- **`bl dome2 remote.launch.py --preset "explore-split voice viz" --map_name
  f11`: pass.** It added `/explore_manager`, `/llm_node` and
  `/dome_viz_bridge` (plus the launcher's own node). All 37 nodes were listed
  once, so no node ran on both machines.
- **The split works end to end.** `/explore_area`
  (`dome_nav_msgs/action/ExploreArea`) was served from the VM, accepted a
  goal, and the robot drove.
- **The exploration ended early: the robot was physically stuck** (confirmed
  by the operator). Goal #1 timed out after 44 s; #2, #3 and #4 each made no
  progress for 20 s. The explorer then logged "Robot wedged" at
  (-0.97, -0.69) and stopped itself, with outcome 2 (`NO_TARGETS_BLOCKED`).
  This is navigation, not launching: see dome_nav's F29.
- **Why goal #1 was beside a wall:** the wall was not on the map yet. The goal
  was an unknown cell 0.69 m from the nearest *mapped* wall; the map after
  the run has a wall 0.08 m from it, between it and the robot.
- **The VM ran an old dome_nav build** (installed 2026-12-01, source at
  2c0a8db of 2026-12-03), so the explorer lacked F46's later fixes. Replaying
  goal #1 through the current source picks nearly the same point, so the old
  build did not cause that choice. The Pi's build was not checked.
- **Services in their own launch: pass.** `--preset explore-split --map_name
  f11` and `--preset "voice viz"` ran as two launches on the VM. The explorer
  belonged to the first, the LLM node and viz to the second. All 38 nodes
  were listed once. No goal was sent in this run.
- **`/explore_manager_node` did not reappear** in any of these listings. The
  9 listings of 2026-12-03 remain unexplained.
- **Non-terminal shell only:** the launcher prints "Input is not a terminal"
  and "Aborted!", then starts everything normally.

### Rerun after rebuilding dome_nav (2026-12-04, 12:10, map `f11b`)

The operator rebuilt dome_nav and ran the same split preset and goal.

- **Pass: the exploration finished by itself.** `EXPLORED_DONE` after 3 min
  54 s: 11 goals sent, 9 reached, 2 aborted (#2 and #3), none stuck.
- **What changed:** dome_nav 9da9625 made path distance (F30) the robot's
  default, the clearance margin went from 0.05 m to 0.20 m, and the collision
  monitor is now a 0.14 m circle (read from the live node on the Pi). One run
  in a different map session does not show which of them mattered.
- **Correction to the note above:** the replay that picked nearly the same
  goal #1 had path distance off. With it on, the replay picks (-1.14, 0.44),
  in known free space.
- **viz did not come from dome2 in this run.** A directly started dome_viz
  already held port 8080, so dome2's `bridge_node` exited with "address
  already in use". The explorer and the LLM node were unaffected. viz had
  passed in the two earlier VM launches.
