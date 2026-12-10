# Current Status — dome2

## Open

### Status when we left off (2026-12-09)

**F06's fourth decision now has evidence, and F17 is written.** Nothing was
coded; no feature closed. `twist_mux` was tried by hand against a running
sim on the VM. Full run in `process/04-tasks/results/TF06-results.md`;
durable facts in `notes.md` (*The sim on the VM*).

- **The sim has no velocity gate.** The map page's `/cmd_vel_page` and
  `/cmd_vel_stop` have no subscriber, because `twist_mux` is started by
  `drivers.launch.py`, which is robot-only. Started by hand it carries the
  page's drive through correctly, so nothing is missing from dome_viz.
- **A dropped publisher is a runaway robot in sim:** Gazebo's diff drive
  latches the last command. The sim needs its own watchdog — now a stage-5
  requirement (TF06.6).
- **The `twist_mux` choice itself is still the user's** (TF06.0): run it in
  sim and move the sim collision monitor to `cmd_vel_nav2`, or accept a
  view-only sim page and say so in the README.
- **F06 also gained a driving stage** (stage 5 now "viewing and driving")
  and **F17** was written: mission, vision and voice in sim, following F06.
  Not approved, unranked, `[new]` in the backlog.
- **The 2026-12-08 cleanup pass is pushed as of this checkpoint.**

### Next

**Approved to start: F06's TF06.0 only** — and the user says when. The rest
is not in order; the order is `stack/backlog-rank.md`, which `make backlog`
prints with every package's open work (F15).

**Approved**

- **F06, TF06.0** on the VM: settle the four decisions (launch shape, sim
  URDF, `dome_nav`'s `sim_*.launch.py`, `twist_mux` in sim). The fourth has
  its evidence; the choice is the user's. Don't start until the user says so.

**Ready, not approved**

- **Try dome_nav's slam fix on the robot** (its I33: slam added a scan only
  about every 0.9 m, so the map froze after short moves). Run split
  exploration with a new map name: `explore.launch.py --map_name f11c
  --explorer False` on the Pi, `station.launch.py --explorer True --map_name
  f11c` on the VM. Watch for EKF "Failed to meet update rate" errors.
- **F16's demo, TF16.6**, on the VM — all that is left of `dm`.
- **dome_voice F15's TF15.2:** faster speech on the robot. Steps are in
  dome_voice's `current.md`.
- **dome_vision's shutdown-abort chore** (the vision node aborts on a UI
  stop), then re-test a UI stop for the abort and I06's flood.
- **I02: a full-stack run with drive** on 2 NN threads, watching
  `journalctl -kf | grep -i voltage`.
- **EKF "Failed to meet update rate"** (30 Hz; updates took 40-300 ms), seen
  with drivers, control, voice and pad on 2026-11-22. Undiagnosed: compare
  `top` idle vs. while the robot speaks. Candidates: `voice_input`'s wake
  word and STT, Piper.
- **dome_viz chore:** "Robot not connected" while the camera streams.
- **Measure the Pi's CPU cost of `station.launch.py` on the Pi.** No figures
  exist anywhere; method is in dome_viz's TF01 (`top -b -d 60 -n 2`).
- **F17**, once F06's five stages work on the VM.
- Resume **F02**. TF02.0 and TF02.1 could start now.

**Waiting on something**

- `dome_control`'s **F19** (dome_mission `/intent` integration) — tracked in
  that package; F02's TF02.2 and TF02.3 wait for it.

### Chores

- `colcon test` on one sibling package. Unverified everywhere: on 2026-12-08
  the base stack was running, so nothing was rebuilt. Stop it, build one
  package (plain `colcon build`), then run `colcon test` on it.
- **The sibling packages' `current.md` files still have the old handoff
  heading and layout.** `.claude/` itself is in sync everywhere.

### Decisions pending

- **`dome_control`'s `control.yaml` is parked by the user.** It lives in
  `~/.dome/config`, untracked, and `config set` rewrites it. The repo copy,
  `config/control-config.yaml`, is used by nothing.
- **Four `[new]` items are unranked:** dome2/F17, dome_nav/F37, F50, F51.
  Rank them or leave them.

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
