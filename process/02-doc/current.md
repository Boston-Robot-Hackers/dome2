# Current Status — dome2

## Open

### Status when we left off (2026-12-10)

**F06 is closed.** The VM runs the whole stack in Gazebo with one command. Details in `TF06-results.md`; facts in
`notes.md` (*The sim on the VM*).

- **Run it:** `dm sim WORLD=house MAP=house1`, then `dm sim-explore`. Both
  set `ROS_DOMAIN_ID=42`. Station is included; the page's arrows drive the
  sim (dome_viz's new `--replay`, so sim time alone no longer turns them off).
- **TF06.10 done by the user** (drove the sim from the page); F06 closed
  2026-12-10.
- **dome_nav's `sim_*` launches are deleted**, so `dome_mission`'s
  `mission_explore` sim mode is broken (accepted by the user).
- **Explorer findings from the `house` world** went to dome_nav: I35 (goal
  at the map's edge floods NavFn errors) and I24 (blacklist cleared, same
  goal re-sent). dome_nav **F52** (faster on long goals) is written, ranked
  low (above only the voice items), three decisions open.
- **Camera pitch is now 4.0 degrees down, was 5.0** (2026-12-10, from the
  robot): `config/dome3.urdf` and `config/dome3_sim.urdf`. The old value was
  fitted with a wrong focal length (dome_vision I08, fixed). Base must be
  restarted on the robot to pick it up.
- **A wider tidy of launch files and make targets** is sketched in F18's
  notes. The user isn't happy with it yet; nothing to do until they decide.
- **Literate docs regenerated** (`/literate`): 00, 01, 03, 04, 05 updated;
  new `06-simulation.md`. Chapter 01's argument-passing section corrected
  (includes get the *top-level* file's arguments).
- **Committed this checkpoint:** dome2 only (F06 close, docs, a usage comment).

### Next

**Approved to start: F17** (2026-12-10). The rest
is not in order; the order is `stack/backlog-rank.md`, which `make backlog`
prints with every package's open work (F15).

**Approved**

- **F17**, a camera in the sim (`F17-camera-in-sim.md`), approved
  2026-12-10. F06 is closed, so it can start: TF17.0.

**Ready, not approved**

- **F18**, voice in base (not to start yet). Its notes hold the proposed
  launch/make tidy; the user is still deciding.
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
- **The launch/make tidy** (F18's notes): control into base, `dev`, and
  `replay` as make or launch.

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
