# Current Status — dome2

## Open

### Pick up here (2026-12-07)

**F15 (stack backlog) is closed.** F16 (`dm`) is built; only its demo is
left (TF16.6, on the VM). F15's demo passed on the Pi; the VM was not run
(accepted by the user).

- **The Pi was upgraded and rebuilt clean** (apt upgrade 09:08, 29 packages
  built, all OK). `python3-aiohttp` and `python3-pydantic` were missing and
  are installed. Ready for the `f11c` slam run.
- **`rosdep` on this workspace needs `-r`:** two keys have no definition
  (`dome_vision`, a plain library; `gazebo_ros_pkgs` in linorobot2).
- **`make backlog` on a badly formatted rank block** stops with a Python
  traceback (`RankFileError`). Right message, untidy. No chore filed.

**Earlier (2026-12-06):**

- **`make backlog`** prints the stack's open work; the order is
  `stack/backlog-rank.md`, which only the user changes. The rule is in the
  `j3` kit, *larger projects*. Every package's CLAUDE.md names dome2.
- **`dm <target>`** runs dome2's Makefile from any directory. On the VM:
  `git pull` in `~/rosutils` once by hand, open a new terminal, `dm pull`.
- **Seven packages have a `.claude/` older than the kit** (all but dome2,
  dome_nav, dome_viz), so `/start` there doesn't show the backlog yet.
  Syncing them is the user's call.

**Earlier (2026-12-05):**

**F14 is closed: the map page's Stop halts every velocity source.**
twist_mux in base is the only publisher of `/cmd_vel`. The demo passed on
the robot; `test_cmd_vel_gate.py` and `make check-cmd-vel` guard it.

- **Pushed together:** dome2, dome_control, dome_pad, dome_nav, dome_viz,
  ros2diag. On the VM: `make pull`, then rebuild (plain `colcon build`).
- **dome_control publishes `/cmd_vel_control` in code** now, so its CLI is
  behind the stop too (checked on the robot).
- **Build rule changed:** plain `colcon build`, never `--symlink-install`
  (user, 2026-12-05). Docs and `notes.md` updated.
- **dome_viz F06 is closed** (2026-12-06): its remaining demo steps passed
  on the robot. Recorded in dome_viz, not yet committed.
- **Unmeasured:** the Pi's CPU cost of running `station.launch.py` on the
  Pi. No figures exist anywhere; method is in dome_viz's TF01 (`top -b -d 60
  -n 2`).
- **Next:** the slam run, first in `stack/backlog-rank.md`. The installed slam params were
  checked on the Pi tonight: 0.3 and 0.0.
- Stale literate docs: 02, 03 (twist_mux in drivers), 05 (`cmd_vel_check.py`).

### Next

**Not in order.** The order is `stack/backlog-rank.md`; `make backlog`
prints it with every package's open work (F15).

- **Try dome_nav's slam fix on the robot** (its I33: slam added a scan only
  about every 0.9 m, so the map froze after short moves). Run
  split exploration with a new map name: `explore.launch.py --map_name f11c
  --explorer False` on the Pi, `station.launch.py --explorer True --map_name
  f11c` on the VM. Watch for EKF "Failed to meet update rate" errors.
- **dome_voice F15's TF15.2:** faster speech on the robot. Steps are in
  dome_voice's `current.md`.
- **dome_vision's shutdown-abort chore** (the vision node aborts on a UI
  stop), then re-test a UI stop for the abort and I06's flood.
- **I02: a full-stack run with drive** on 2 NN threads, watching
  `journalctl -kf | grep -i voltage`.
- **EKF "Failed to meet update rate"** (30 Hz; updates took 40-300 ms), seen
  with drivers, control, voice and pad on 2026-11-22. Undiagnosed: compare `top` idle vs. while
  the robot speaks. Candidates: `voice_input`'s wake word and STT, Piper.
- **dome_viz chore:** "Robot not connected" while the camera streams.
- **F06, TF06.0** on the VM. Approved, but don't start until the user says so.
- **Move the power load test here from `dome_semantic`:**
  `tools/power_load_test.sh`, `tools/power_summary.awk`,
  `test/test_power_load_test.py`, `process/02-doc/power_testing.md`. See
  `dome_semantic`'s `current.md` for the references to update. Overlaps F02.
- Land `dome_control`'s F19 (dome_mission `/intent` integration), tracked
  in that package.
- Resume F02. TF02.0 and TF02.1 could start now; TF02.2 and TF02.3 wait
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
