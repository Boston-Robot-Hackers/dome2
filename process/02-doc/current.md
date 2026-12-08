# Current Status — dome2

## Open

### Status when we left off (2026-12-08)

**A cleanup pass across the stack, committed in each repo, not pushed.**
F16 (`dm`) is built; only its demo is left (TF16.6, on the VM).

- **`.claude/` is the same everywhere.** dome_nav's four newer files went
  into `j3`, then `j3` out to every other package, `dome` and `metawtf`
  included. Each kept its own `settings.json`; dome_control, dome_voice,
  metawtf and `dome` have the `ruff`-without-`uv` hook.
- **The handoff heading is now `### Status when we left off`,** and
  `### Next` has two new rules (`.claude/process.md`). The sibling
  packages' `current.md` files still have the old heading and layout.
- **The power load test lives here now** (`tools/power_load_test.sh`,
  `process/02-doc/power_testing.md`), moved from dome_semantic.
- **All nine sibling packages declare pytest in `setup.py`.** `colcon test`
  is unverified: the base stack was running, so nothing was rebuilt. Stop
  it, build one package (plain `colcon build`) and run `colcon test` on it.
- **`make backlog`** gives a one-line error on a bad rank block.
- **`rosdep` on this workspace needs `-r`:** two keys have no definition
  (`dome_vision`, a plain library; `gazebo_ros_pkgs` in linorobot2).
- **`dm <target>`** runs dome2's Makefile from any directory. On the VM:
  `git pull` in `~/rosutils` once by hand, open a new terminal, `dm pull`.
- **No literate doc** for `backlog.py`, `launch_refusal.py` or the power
  tools (user, 2026-12-08: not wanted).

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
- Land `dome_control`'s F19 (dome_mission `/intent` integration), tracked
  in that package.
- Resume F02. TF02.0 and TF02.1 could start now; TF02.2 and TF02.3 wait
  for F19.

### Chores

- `colcon test` on one sibling package, once the base stack is stopped
  (see the handoff above).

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
