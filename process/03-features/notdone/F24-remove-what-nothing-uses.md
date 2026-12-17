# F24 — Remove what nothing uses; one copy of what is shared

**Priority**: not set (the user's call)

**Date Created:** 2026-12-17

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: The cleanup from the code review of 2026-12-17. The robot should behave
exactly as before. Filed here because it spans repos. The bugs from the same review are
separate: dome_nav I46 to I48, dome_vision I10 and I11, dome_voice I04 and I05.

## Remove

- **dome_nav:** `nav2_params_explore_real_mini.yaml`, `HelloWorldAlgorithm`, `select_cell`, and
  the optional hooks that only tests use.
- **dome_telemetry:** `ups_old_status.py`.
- **dome_vision:** the `target_<id>` transform sent for every detection.
- **dome_mission:** `mission_explore.launch.py`'s `sim_mode`, which includes a missing file.
- **dome_semantic:** matching by size and by embedding, false-split recovery, the matcher used
  when class profiles are off, and their settings. The node never supplies a size or an embedding.

## One copy

- Metres to map cell, yaw from a quaternion, and the two `rotation_matrix` functions, in
  `dome_common`.
- **Nav2 settings:** one base file, with small files for what differs on the robot and in the sim.

## Split

- `explorer_manager_node.py` (over 1,100 lines) and `dome_vision_ros/node.py` (over 800).

## Decisions

- **D1, open:** is dome_semantic's size and embedding matching still wanted for its F33? If so,
  it stays and only the rest goes.
- **D2, open:** the sim's speed limits and inflation differ from the robot's. Should it use the
  robot's, so that it tests the same behaviour?

## Not included

`dome_nav`'s old launch files and their Nav2 files are F36's to remove, and dome_control is F23's.

## How to Demo

**Setup**: both computers pulled and built.

**Steps**:
1. `dm explore MAP=<name>`, then start exploring. **The robot moves.**
2. `dm sim` on the VM, then `dm sim-go`.

**Expected output**: both explore as before. `ros2 topic echo /tf` shows no `target_` frames.
