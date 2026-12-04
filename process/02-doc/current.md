# Current Status — dome2

## Open

### Pick up here (2026-12-03, evening)

**F11's TF11.10 is half done.** Results are in
`process/04-tasks/results/TF11-results.md`. 222 passed, 9 skipped.

- **Done on the Pi:** all three refusals start nothing. The robot half of
  `--preset "explore-split voice viz" --map_name f11` came up: drivers, slam,
  Nav2, voice and the announcer. The robot spoke but did not move, because
  no explorer was running (the VM half had not been started).
- **Still to do, on the VM** with `ANTHROPIC_API_KEY` set, robot half up:
  1. Stop any directly started viz (`make stop` in dome_viz).
  2. `bl dome2 remote.launch.py --preset "explore-split voice viz" --map_name f11`
     Expect the explorer, the LLM node and viz; no node on both machines.
  3. The explorer idles until a goal: `ros2 action send_goal /explore_area
     dome_nav_msgs/action/ExploreArea "{map_name: ''}"` (action name
     inferred from dome_mission's client; the robot then drives).
  4. `--preset "voice viz"` in its own launch, next to an activity launch.
- Then record the results and `/close-feature 11`.
- **Unexplained:** `/explore_manager_node` was listed 9 times with no
  explorer process on the VM and no `/explore_area` server; the robot said
  "exploring" anyway. Run `pgrep -af explore` on the Pi.
- **A refused launch now shows its reason below better_launch's banner,
  boxed in stars** (b6fabf6; confirmed on the Pi).
- **The viz arrows are on only through dome2** (`--options viz`, `--preset
  viz`) or dome_viz's `make drive`; `make view` leaves them off. Intended.
- **TF05.6 may be finished:** `NOT_YET_CONVERTED` is empty, but whether
  `colcon test` still runs 0 tests in dome2 is unchecked.

### Next

1. **F11:** TF11.10, above.
2. **F05:** robot-test TF05.4 (commands in TF05.4), settle TF05.6, then
   TF05.5 (stack docs) and TF05.7 (robot and VM, including
   `--is_interactive`).
3. **dome_voice F15's TF15.2:** faster speech on the robot. Steps are in
   dome_voice's `current.md`.
4. **dome_vision's shutdown-abort chore** (the vision node aborts on a UI
   stop), then re-test a UI stop for the abort and I06's flood.
5. **I02: a full-stack run with drive** on 2 NN threads, watching
   `journalctl -kf | grep -i voltage`.
6. **EKF "Failed to meet update rate"** (30 Hz; updates took 40-300 ms), seen
   with `d c vo p` on 2026-11-22. Undiagnosed: compare `top` idle vs. while
   the robot speaks. Candidates: `voice_input`'s wake word and STT, Piper.
7. **dome_viz chore:** "Robot not connected" while the camera streams.
8. **F06, TF06.0** on the VM. Approved, but don't start until the user says so.
9. **Move the power load test here from `dome_semantic`:**
   `tools/power_load_test.sh`, `tools/power_summary.awk`,
   `test/test_power_load_test.py`, `process/02-doc/power_testing.md`. See
   `dome_semantic`'s `current.md` for the references to update. Overlaps F02.
10. Land `dome_control`'s F19 (dome_mission `/intent` integration), tracked
    in that package.
11. Resume F02. TF02.0 and TF02.1 could start now; TF02.2 and TF02.3 wait
    for F19. F05's launch commands should come first.

### Chores

- Convert the finished task files in `process/04-tasks/done/` to the
  `## Status` table (`chores.md`).
- Stale literate docs, for `/literate`: `04-robot_orchestrator` (F11),
  `00-overview`, `01-dome2_architecture`.

### Decisions pending

- **`dome_control`'s `control.yaml` is parked by the user.** It lives in
  `~/.dome/config`, untracked, and `config set` rewrites it. The repo copy,
  `config/control-config.yaml`, is used by nothing.
- **`rosutils` is still uncommitted** (the user hasn't said whether to
  include it).

### Caveats

- **`uv` isn't installed on the Pi or the VM**, so `/checkpoint`'s `uv run`
  steps fail. Use `/usr/bin/python3 -m pytest`. For ruff, use
  `~/.local/bin/ruff` on the VM and
  `~/ros2_ws/src/dome_vision/.ruff-venv/bin/ruff` on the Pi.
- `package.xml` exec-depends on `dome_telemetry`, which isn't on the remote
  computer. `rosdep install` there will complain; `colcon build` won't.
- **The Mac's test run** has 23 failures from stale checkouts next to dome2.
  Run the suite on the VM after `make pull`.
- `make status-repos` shows dome_control and dome_mission DIRTY (two deleted
  PDFs; an untracked `__pycache__/`), not from recent sessions.
- The pad needs `p` on the Pi (it starts `joy_node`) and `c` for its Status
  key; the `pad` preset carries both.

### Blocked

- **F02 is parked pending `dome_control`'s F19.** `behavior_manager` and
  `mission_node` both subscribe to `/intent` with no coordination.
- **Nav2 modes (B, E) and `mission_explore` are blocked on `dome_nav` I13**,
  which also holds the slam_toolbox activation stall (4 of 31 before the
  Kilted upgrade, 0 of 4 after; no chosen fix). F10's TF10.6 did run slam
  and Nav2 on the robot, so check I13's current state.

### Open issues

- I01: wheel/EKF odometry drifts a lot (`map → odom` reached about 1 m).
- I02: the EKF stalled for 10.65 s (2026-11-12); again on 2026-11-17, 1.5 to
  3.4 s three times with no Foxglove client. Cause unknown.
