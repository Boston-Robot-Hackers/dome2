# Current Status — dome2

## Open

### Status when we left off (2026-12-17, evening)

- **The bugs from a review of the whole stack are fixed and pass their tests:**
  dome_nav I46 and I47, dome_vision I10 and I11, dome_voice I04 and I05, and two in
  dome_mission (TF23.4). The cleanup is **F24**, not approved; it waits on D1 and D2.
- **FIRST NEXT (user): an explore run with a bag, on 5 GHz Wi-Fi.** It checks the camera
  stamps (dome_vision I10) and whether the EKF still stalls (I02):

```bash
# pi: must say 5xxx
iw dev wlan0 link | grep freq
# pi, terminal 1
dm explore MAP=thu05
# pi, terminal 2
dm bag
# pi, terminal 3: THE ROBOT MOVES. A minute or two, with several turns
dm explore-start
# pi, after stopping the bag; the lag should be near 0 ms
cd ~/ros2_ws/src/dome2 && python3 tools/image_lag.py ~/.dome/bags/thu05-<date-time>
```

- **A USB Wi-Fi dongle is planned** (I02 has the model and the reason).
- **The VM needs `dm pull`, then `colcon build`** of `dome_common`, `dome_nav`,
  `dome_semantic`, `dome_mission`, `dome_vision`, `dome_vision_ros` and `dome2`.

### Next

**Approved to start: F17** (2026-12-10). F23 is approved up to TF23.3 only. The rest
is not in order; the order is `stack/backlog-rank.md`, which `make backlog`
prints with every package's open work (F15).

**Approved**

- **F17**, a camera in the sim (`F17-camera-in-sim.md`), approved
  2026-12-10. F06 is closed, so it can start: TF17.0.

**Ready, not approved**

- **F23's robot check (user):** Nav2 not running, 2 m of clear floor. `dm base-restart`,
  then `dm pattern NAME=line SIZE=1` and `NAME=square`. **The robot moves.** Also check
  that a spoken announcement is heard.
- **dome_nav I48 (decide, with a robot run):** the explorer gives up on a goal (20 s)
  before Nav2 tries to recover (30 s).
- **F23's TF23.4**: dome_mission handles every `/intent`, with a typed message.
  TF23.0 still has to amend dome_mission's F08 and check Nav2's behavior server.
- **The I42 and I38 robot test**, in dome_nav's `current.md`. Missions now use the
  explorer's own settings; that has not run on the robot either.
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

- **metawtf has two unpushed commits** and is 6 behind its remote; combine them.
- **Literate docs:** a subtle code block starts with an In/Out comment (tried only
  on dome_nav's doc 06). Other docs get it when next updated.
- After `dm base-install` on the robot, check at a real boot that base waits for
  Wi-Fi (`chores.md`, 2026-12-16).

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
- I02: the EKF stalls for up to 32 s while the Pi's Wi-Fi stalls. On 2026-12-17 it was
  much worse on 2.4 GHz. Next: the run above.
- Unexplained, no issue file: on 2026-12-03 `/explore_manager_node` was
  listed 9 times with no explorer on the VM. Not seen on 2026-12-04. If it
  returns, run `pgrep -af explore` on the Pi.
