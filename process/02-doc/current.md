# Current Status — dome2

## Open

### Pick up here (2026-12-03)

**`.claude/` is synced with the j3 kit (b59b667).** New rules to note:
tests are written once in the test-writing task, literate docs only with
`/literate`, task status in a `## Status` table at the top of each task
file, long results in `process/04-tasks/results/`. 220 passed, 9 skipped.

- **Next: F11's TF11.10**, the last open step. The operator runs these in a
  real terminal, robot on blocks or with room to move:
  1. Pi, must refuse: `bl dome2 robot.launch.py --options "d zz v"`
  2. Pi, must refuse (no map name): `bl dome2 robot.launch.py --preset explore`
  3. Pi: `bl dome2 robot.launch.py --preset "explore-split voice viz" --map_name f11`
  4. VM, `ANTHROPIC_API_KEY` set: `bl dome2 remote.launch.py --preset
     "explore-split voice viz" --map_name f11`
  5. VM: `--preset "voice viz"` in its own launch, next to an activity launch.
- Record results in `process/04-tasks/results/TF11-results.md`, then
  `/close-feature 11`.
- **Remote `viz` now includes dome_viz's drive arrows** (dea7a93), so step 4
  brings up a page that can drive the robot.
- Step 3 starts Nav2 and voice; see *Blocked* for what may stop them.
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

- **Voice may not run on the Pi:** on 2026-11-19 piper and its model,
  `openwakeword`, `vosk` and `hey_marvin` were missing (TF05.2, dome_voice).
  The robot was heard speaking on 2026-11-22, so this may be stale; verify.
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
