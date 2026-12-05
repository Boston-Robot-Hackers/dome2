# Current Status — dome2

## Open

### Pick up here (2026-12-05)

**F13 is mostly verified on the robot; `dev` and `explore` are left.** One
launch file per activity, `base.launch.py` first. Since the last robot run,
**the pad's driving moved into base** (user's call): the pad drives in every
activity, and `pad.launch.py` is now control and voice only.

- **On the Pi:** pull and rebuild dome2, then restart base, so the pad
  drives from base. Not yet run in that shape.
- **TF13.7 so far** (results file): `pad` (before the move), `semantic` and
  `station` pass. Left: `dev`, and `explore --map_name test` with a goal.
- **Then ask the user whether F05 closes** as replaced by F13 (its TF05.4
  and TF05.7 are covered by TF13.7).
- **Then TF13.9:** `make base-install` on the Pi and a reboot. The unit has
  never run; what is unverified is in
  `process/04-tasks/results/TF13-results.md`.
- **Waiting for the user's go:** a dome_viz feature, `--open_browser`, so
  `station.launch.py` opens the map page in Firefox once the server is up.
- dome_nav's F40 (`--unit` → `--options`) has no target now that dome2 has
  no `--options`. The user decides its fate.

### Next

1. **Try dome_nav's slam fix on the robot** (its I33: slam added a scan only
   about every 0.9 m, so the map froze after short moves). Check that the
   installed `mapper_params_online_async.yaml` says 0.3 and 0.0, then run
   split exploration with a new map name: `explore.launch.py --map_name f11c
   --explorer False` on the Pi, `station.launch.py --explorer True --map_name
   f11c` on the VM. Watch for EKF "Failed to meet update rate" errors.
2. **dome_voice F15's TF15.2:** faster speech on the robot. Steps are in
   dome_voice's `current.md`.
3. **dome_vision's shutdown-abort chore** (the vision node aborts on a UI
   stop), then re-test a UI stop for the abort and I06's flood.
4. **I02: a full-stack run with drive** on 2 NN threads, watching
   `journalctl -kf | grep -i voltage`.
5. **EKF "Failed to meet update rate"** (30 Hz; updates took 40-300 ms), seen
   with drivers, control, voice and pad on 2026-11-22. Undiagnosed: compare `top` idle vs. while
   the robot speaks. Candidates: `voice_input`'s wake word and STT, Piper.
6. **dome_viz chore:** "Robot not connected" while the camera streams.
7. **F06, TF06.0** on the VM. Approved, but don't start until the user says so.
8. **Move the power load test here from `dome_semantic`:**
   `tools/power_load_test.sh`, `tools/power_summary.awk`,
   `test/test_power_load_test.py`, `process/02-doc/power_testing.md`. See
   `dome_semantic`'s `current.md` for the references to update. Overlaps F02.
9. Land `dome_control`'s F19 (dome_mission `/intent` integration), tracked
   in that package.
10. Resume F02. TF02.0 and TF02.1 could start now; TF02.2 and TF02.3 wait
    for F19.

### Chores

- Nine sibling packages have tests that `colcon test` won't run, because
  `setup.py` doesn't declare pytest (dome2's fix: `extras_require`):
  dome_control, dome_mission, dome_nav, dome_pad, dome_semantic,
  dome_telemetry, dome_viz, dome_voice, metawtf. Not approved yet.
- Convert the finished task files in `process/04-tasks/done/` to the
  `## Status` table (`chores.md`).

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
- **A deleted message leaves stale type support behind.** After a `.msg`
  moves out of a package, an incremental build keeps the old generated
  files and every message of that package fails to import. Remove the
  package's `build/` and `install/` dirs and rebuild (dome_control, 2026-12-05).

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
