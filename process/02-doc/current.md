# Current Status — dome2

## Open

### Pick up here (2026-12-04, night)

**`README.md` now matches the code, and no longer overlaps `stack/README.md`.**
TF05.5 is done. 223 passed, 9 skipped. Nothing was launched this session; the
robot wasn't available.

- **The user has more to do on launch files** and hasn't said what yet. Ask.
- **Without the robot:** TF05.7's VM half (Next, item 2). Then the pytest
  declaration in nine sibling packages (Chores; needs approval), or F06's
  TF06.0 (needs the user's word).
- **With the robot:** dome_nav's slam fix (Next, item 1), then TF05.4 and the
  rest of TF05.7.
- **Check on the Pi:** the README's environment variables and prerequisites
  came from reading code on the VM, e.g. `LINOROBOT2_LASER_SENSOR`.

### Next

1. **Try dome_nav's slam fix on the robot** (its I33: slam added a scan only
   about every 0.9 m, so the map froze after short moves). On the Pi, with the
   robot half stopped: pull dome_nav, `colcon build --symlink-install
   --packages-select dome_nav`, check that the installed
   `mapper_params_online_async.yaml` says 0.3 and 0.0, then run the split
   exploration with a new map name (`f11c`). Watch for more EKF "Failed to
   meet update rate" errors. The last run, `f11b`, ended `EXPLORED_DONE` with
   9 of 11 goals reached, but left openings it never looked into (dome_nav I32).
2. **F05:** robot-test TF05.4 (commands in TF05.4), then TF05.7 (robot and
   VM, including `--is_interactive`). TF05.7's VM half doesn't need the robot:
   `remote.launch.py`, a package-level file alone, `--is_interactive`.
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

- Nine sibling packages have tests that `colcon test` won't run, because
  `setup.py` doesn't declare pytest (dome2's fix: `extras_require`):
  dome_control, dome_mission, dome_nav, dome_pad, dome_semantic,
  dome_telemetry, dome_viz, dome_voice, metawtf. Not approved yet.
- Convert the finished task files in `process/04-tasks/done/` to the
  `## Status` table (`chores.md`).
- Stale literate docs, for `/literate`: `04-robot_orchestrator` (F11),
  `03-subsystem_launches`, `05-stack_tools`, `00-overview`,
  `01-dome2_architecture`.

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
- The pad needs `p` on the Pi (it starts rosbridge and teleop) and `c` for its Status
  key; the `pad` preset carries both.

### Blocked

- **F02 is parked pending `dome_control`'s F19.** `behavior_manager` and
  `mission_node` both subscribe to `/intent` with no coordination.
- **Nav2 modes (B, E) and `mission_explore` are blocked on `dome_nav` I13**,
  which also holds the slam_toolbox activation stall (4 of 31 before the
  Kilted upgrade, 0 of 4 after; no chosen fix). F10's TF10.6 and F11's
  split runs did run slam and Nav2 on the robot, so check I13's current state.

### Open issues

- I01: wheel/EKF odometry drifts a lot (`map → odom` reached about 1 m).
- I02: the EKF stalled for 10.65 s (2026-11-12); again on 2026-11-17, 1.5 to
  3.4 s three times with no Foxglove client. Cause unknown.
- Unexplained, no issue file: on 2026-12-03 `/explore_manager_node` was
  listed 9 times with no explorer on the VM. Not seen on 2026-12-04. If it
  returns, run `pgrep -af explore` on the Pi.
