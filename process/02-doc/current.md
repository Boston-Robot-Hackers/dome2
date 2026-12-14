# Current Status — dome2

## Open

### Status when we left off (2026-12-13, evening)

- **FIRST NEXT: dome_nav F37's robot run `low6`.** The depth filter was rebuilt;
  start at dome_nav's `current.md`, first bullet. Needs the robot.
- **Literate docs were refreshed** here and in dome_nav (a teammate's work, only
  one of them read through). Committed, not pushed.
- **Offered, not answered:** an issue for `dm explore` starting a second stack
  while one runs (it spoiled run `low4`); two chores, the duplicate `dome_home()`
  in dome_telemetry and `write_config` briefly emptying its file; and whether the
  undocumented modules (14 in dome_nav, 2 tools here) get docs.
- **The VM needs `dm pull`** for the newer `dm` targets (`explore-start`,
  `clear-costmap`).
- **Waiting for the user's rank:** dome_nav I38 (High) and I37, and dome_viz F10 (camera
  dropdown; mockup settled, parked).
- **I02 (EKF stalls), rank 1, next step:** the WiFi test with the robot still,
  described in the issue. The user said *not yet* to planning its script.
  Cutting WiFi also cuts ssh, so it must run by itself and restore WiFi.
- **F19 written, not approved:** launch files named for what they start, no
  `--unit`, 12 make targets in place of 18, changed over in three stages so
  base never fails to start. It waits for the user's six answers (TF19.0).
- **F18 comes after F19.** The tidy notes moved from F18 to F19.

### Next

**Approved to start: F17** (2026-12-10). The rest
is not in order; the order is `stack/backlog-rank.md`, which `make backlog`
prints with every package's open work (F15).

**Approved**

- **F17**, a camera in the sim (`F17-camera-in-sim.md`), approved
  2026-12-10. F06 is closed, so it can start: TF17.0.

**Ready, not approved**

- **F20's demo, TF20.8**, on the robot and the VM: all that is left of `dm`
  as the front door (built 2026-12-12). The robot moves in it.
- **F18**, voice in base (not to start yet; after F19).
- **F19**, launch files named for what they start, no `--unit`. Its make
  targets were done in F20; its other decisions wait in TF19.0.
- **F16's demo, TF16.6**, on the VM — all that is left of `dm`.
- **dome_voice F15's TF15.2:** faster speech on the robot. Steps are in
  dome_voice's `current.md`.
- **I02: a full-stack run with drive** on 2 NN threads, watching
  `journalctl -kf | grep -i voltage`.
- **dome_viz chore:** "Robot not connected" while the camera streams.
- **Measure the Pi's CPU cost of `station.launch.py` on the Pi.** No figures
  exist anywhere; method is in dome_viz's TF01 (`top -b -d 60 -n 2`).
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
- **The launch/make tidy:** F19's decisions, and in F18 whether control
  goes into base.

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
- **Driving on a saved map waits on dome_nav F36's TF36.3** (was I13).

### Open issues

- I01: wheel/EKF odometry drifts a lot (`map → odom` reached about 1 m).
  Medium; a calibration drive once I02 is fixed.
- **I02, do as soon as possible** (user, 2026-12-12): the EKF stalls for up to
  27 s; seen on four days in December. Long stalls are probably WiFi, short
  ones possibly load. Next: the WiFi test with the robot still, in the issue.
- Unexplained, no issue file: on 2026-12-03 `/explore_manager_node` was
  listed 9 times with no explorer on the VM. Not seen on 2026-12-04. If it
  returns, run `pgrep -af explore` on the Pi.
