# Current Status — dome2

## Open

### Status when we left off (2026-12-15)

- **FIRST NEXT (user): the robot test in dome_nav's `current.md`**, commands included.
  It checks I42 (Nav2 shut down mid-run) and I38 (a goal behind a shut door).
- **Literate docs redone here and in dome_nav**, under a new prompt
  (`.claude/literate.md`; same text in `j3`, every DOME repo and metawtf). Docs
  describe the code as it is, with no history, and name their modules under
  `covers`. New rule, tried only on dome_nav's doc 06: a subtle code block starts
  with an In/Out comment. Other docs get it when next updated.
- **`dm explore` steers around low things by default** (`LOW=0` turns it off).
- **Changed in dome_nav, not run on the robot:** missions now use the explorer's
  own settings.
- **metawtf has two unpushed commits** and is 6 behind its remote; combine them
  first. dome_voice has an uncommitted `current.md` edit and I03 move.
- **New issues, both ranked:** I03 here, I41 in dome_nav (High).
- **F19's decisions are settled** (TF19.0). F19 itself is not approved to start;
  F18 comes after it.
- **The VM needs `dm pull`** for the newer `dm` targets (`explore-start`,
  `clear-costmap`).

### Next

**Approved to start: F17** (2026-12-10). The rest
is not in order; the order is `stack/backlog-rank.md`, which `make backlog`
prints with every package's open work (F15).

**Approved**

- **F17**, a camera in the sim (`F17-camera-in-sim.md`), approved
  2026-12-10. F06 is closed, so it can start: TF17.0.

**Ready, not approved**

- **F22**, `dm bag` (built, used once): `CAMERA=0` on the robot (TF22.3), then tests,
  README and spec (TF22.4).
- **F21's last steps**, `dm nav2` and `dm slam` (built and driven): TF21.0 (help
  screen), TF21.5 (`dm rviz` against the robot), TF21.7 (camera load), TF21.8
  (tests, spec, README).
- **F20's demo, TF20.8**, on the robot and the VM: all that is left of `dm`
  as the front door (built 2026-12-12). The robot moves in it.
- **F18**, voice in base (not to start yet; after F19).
- **F19**, launch files named for what they start, no `--unit`. Its make
  targets were done in F20; TF19.0's decisions are settled. Next: TF19.1.
- **F16's demo, TF16.6**, on the VM — all that is left of `dm`.
- **dome_voice F15's TF15.2:** faster speech on the robot. Steps are in
  dome_voice's `current.md`.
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
- **The launch/make tidy:** in F18, whether control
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
  Medium; next is a calibration drive, which no longer waits on I02.
- I03: `dm explore` starts a second stack while one runs; spoiled `low4`.
- I04: wheels spinning on a slippery spot turn the odometry. **Next (user): a short
  `dm bag` run over that spot;** then decide whether turning comes from the IMU alone.
- I02, **deferred** (user, 2026-12-15): the EKF stalls for up to 27 s. If a
  stall recurs, log it in the issue and reopen it.
- Unexplained, no issue file: on 2026-12-03 `/explore_manager_node` was
  listed 9 times with no explorer on the VM. Not seen on 2026-12-04. If it
  returns, run `pgrep -af explore` on the Pi.
