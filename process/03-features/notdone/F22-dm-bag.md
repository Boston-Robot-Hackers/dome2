# F22 — `dm bag`: record the running map to a bag

**Approved by the user, 2026-12-16 (TF22.1, TF22.2) and built the same day. The run on the robot (TF22.3) and the tests (TF22.4) are left.**

**Priority**: not set (only the user ranks; `stack/backlog-rank.md` is untouched)

**Date Created:** 2026-12-16

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: One more target on the robot. `dm bag` records the run in
progress to a bag for later analysis, and names the bag after the map that
slam is making.

## The user's words (2026-12-16)

"Add a command to dm (makefile) to create a bag based on the current map."

## Why

Today recording means pasting a `ros2 bag record` line of about 20 topics from
an old results file, and typing the bag's name by hand. Those lines differ from
one another, so bags from different runs do not hold the same topics.

## Proposed behaviour

```
dm bag              record the running map, with the camera
dm bag CAMERA=0     leave out the camera topics: smaller, less load on the Pi
```

- **The map's name comes from the running stack.** `/slam_manager` holds the
  map's path in its `map_persist_path` parameter; the last part is the name.
  `dm explore`, `dm slam` and `dm semantic` all start `slam_manager`.
- **The bag goes to** `~/.dome/bags/<map>-<YYYYMMDD-HHMM>` (under `DOME_HOME`
  when it is set), as mcap. `ros2 bag record` refuses a folder that exists, so
  the time lets one map be recorded more than once.
- **It prints the bag's path, then records until Ctrl-C.** Ctrl-C must reach
  the recorder and let it finish, so that it writes `metadata.yaml`.
- **If no `slam_manager` answers**, it records nothing, says to start
  `dm explore` or `dm slam` first, and exits with an error.
- **Robot only**, like `explore`. It moves nothing.

## Topics

**Always:** `/map /scan /odom /odom/unfiltered /imu/data /tf /tf_static /plan /local_costmap/costmap
/global_costmap/costmap /cmd_vel_nav /cmd_vel_nav2 /cmd_vel
/collision_monitor_state /behavior_tree_log /explore/status /explore/markers
/dome_nav/events /rosout`, and the action `/navigate_to_pose`.

**Left out by `CAMERA=0`:** `/oak/image/compressed /oak/depth_small
/oak/depth_small/camera_info /dome_nav/depth_marks /local_costmap/voxel_grid`.

This is the list used for `low6` (dome_nav `TF37-results.md`), plus the action, and the raw
wheel and IMU data the EKF joins (added 2026-12-16; I04 needs them).

## Facts behind it

- **Size:** `low7`, with these camera topics, is 1.2 GB for 20 minutes. The
  Pi had 27 GB free on 2026-12-16.
- **Actions need `--actions`, last on the line.** Named as topics they are
  dropped (dome_viz `notes.md`). `--topics` and `--actions` work together
  (tried 2026-12-16).
- **The action gives its feedback and status only.** The goal's pose and the
  result are service calls, which are recorded only if Nav2 has service
  introspection on; a trial goal left 0 events.
- **Known risk:** on 2026-12-06 a recording on the Pi got 0 messages on
  `/explore/status` and `/explore/markers` (dome_viz TF08.0). `low7` got both.
  The demo checks the counts.

## Not included

- **`dm nav2`**: it runs no `slam_manager`, so the map's name is not there to
  read. The error message says so.
- **The sim.** The target is robot only.
- **Starting the recording from `dm explore`.** It stays a separate command.
- **Copying bags to the VM, or deleting old ones.**

## Decided by the user, 2026-12-16 (TF22.0)

1. **The camera is on by default**; `CAMERA=0` turns it off. It costs about
   60 MB a minute, and some load on the Pi that has not been measured.
2. **The bag's name** is `<map>-<YYYYMMDD-HHMM>`.
3. **The target** is `dm bag`.

## How to Demo

**Setup**: base is up on the robot; `dm explore MAP=bagtest` runs in terminal 1.
The robot does not need to move.

**Steps**:
1. In terminal 2, `dm bag`. Wait a minute, then Ctrl-C.
2. `ros2 bag info` on the path it printed.
3. `dm bag CAMERA=0` for a minute, Ctrl-C, and `ros2 bag info` again.
4. Stop terminal 1, then `dm bag`.

**Expected output**: Steps 1 and 3 make two bags named `bagtest-<time>`, each
with a `metadata.yaml`. `/map`, `/scan`, `/odom`, `/tf` and `/explore/status`
have messages in both; the camera topics are only in the first. Step 4 records
nothing and says to start `dm explore` or `dm slam`.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
