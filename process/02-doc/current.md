# Current Status — dome2

## Open

### Status when we left off (2026-12-30, review follow-up)

- **A review of the whole stack is being worked through, one item at a time.**
  The checklist is `~/ros2_ws/review/RECOMMENDATIONS.md` (R1 to R65); that
  folder is on the Pi only, in no repo. Next is R13's import test in dome2,
  proposed and not approved.
- **Decided (user, 2026-12-30):** the dome_control CLI is deprecated; the
  can/cup detector is deprecated and discovery is the product; a stop holds
  until it is released by hand, and only a base restart starts released (R21
  builds it; not started).
- **Measured on the robot:** the base stops by itself about 0.5 s after the
  last `/cmd_vel` (`notes.md`, *The velocity gate*).
- **On the Pi, still to build:** `dome_vision_ros` first, then
  `cbp -c dome_semantic`. `cbp -c` is a clean build, new in `~/rosutils` and
  not committed there.
- **Left uncommitted, not this session's:** `stack/backlog-rank.md` (D22, D24).

### Status 2026-12-18

- **This session's work is committed and pushed** in dome2, `~/j3`, dome_nav and
  the eight other siblings (the new *larger projects* text). **Left uncommitted:
  another session's edits** (object discovery: here, dome_semantic, dome_vision,
  and dome_nav's TF51).
- **F25 is built, not closed:** the backlog is ten ranked features and no issues
  (`make backlog`). Left: your demo (three steps in the feature file), then
  `/close-feature 25`. Issues now have no order across packages.
- **dome_nav: its `02-doc` was cleaned up, and F57 (the metre cost) is built
  behind a switch.** Next there is four robot runs; steps in dome_nav's `current.md`.
- **The items below are from 2026-12-17 and still stand.**
- **F23 is built up to TF23.5.** `mission_node` (dome_mission) handles every `/intent`,
  now a typed message in the new `dome_mission_msgs`; dome2 starts it wherever it
  starts voice input; `pad` and `dev` no longer start dome_control. TF23.1 (announcement
  heard) and TF23.2 (`line`, `square`) passed on the robot.
- **Voice is on the keyword path for now** (user, 2026-12-17): `command_path: grammar`,
  wake word "hey marvin", in dome_voice's `config/voice.yaml`. It needs no VM. The
  LLM path failed that evening with "couldn't reach my brain": the VM's request to
  Claude failed, **cause not found**; the reason is the `Claude request failed:` line
  in the VM's `dm station` log. To go back: `command_path: llm`, `wake_word: hey_jarvis`.
- **FIRST NEXT (user): the voice test on the robot.** Keep the page's Stop in reach.

Base must be up (it speaks and runs `mission_node`). Then:

```bash
dm explore MAP=<name>      # pi
bl dome2 pad.launch.py     # pi
ros2 topic info /intent -v | grep -E 'Node name|Topic type'      # pi
```

  The `pad.launch.py` log must say "grammar path", and `mission_node` (from
  base) and `voice_input` must show `dome_mission_msgs/msg/Intent`.

  Say "hey marvin", wait for the beep, then in turn: "status", "help", "left" (**the
  robot turns 90°**), "explore" and then "stop" (**the robot moves**).
- **The VM needs `dm pull`, a `colcon build` of the ten packages in `notes.md`
  (*Tests and builds*) and `dm station`** before the pad's Status key works.
- **Still to run (user): the explore run with a bag on 5 GHz Wi-Fi**, for the camera
  stamps (dome_vision I10), the EKF stalls (I02) and `dome_common` on the robot (TF23.3):
  `iw dev wlan0 link | grep freq` must say 5xxx; `dm explore MAP=thu05`; `dm bag`;
  `dm explore-start` (**the robot moves**); then
  `python3 tools/image_lag.py ~/.dome/bags/thu05-<date-time>` in `~/ros2_ws/src/dome2`.
- **A test run moved the robot today.** dome_mission's node tests, run while an explore
  stack was up, sent it an exploration goal (19:51). Its `test/conftest.py` now turns
  ROS discovery off. **The other packages' node tests have not been checked for this:**
  do not run a test suite while a stack is up.
- **Stale installed launch files on the Pi:** `mission_explore` and `robot_explore`
  stay in `~/ros2_ws/install` until those `install/` directories are cleared (`cbp -c`).
- **dome_mission's literate docs were rewritten**; `LOCATE_START` and the `LOCATING`
  state are removed (user). The Pi needs `colcon build --packages-select dome_mission`.
- The whole-stack review's cleanup is **F24**, not approved. A USB Wi-Fi dongle is
  planned (I02).

### Next

**Approved to start: F17** (2026-12-10). F23 is approved up to TF23.5, all built;
TF23.6 needs a go. The order of features is `stack/backlog-rank.md` (`make backlog`); issues are not ranked (F25).

**Approved**

- **F17**, a camera in the sim (`F17-camera-in-sim.md`), approved
  2026-12-10. F06 is closed, so it can start: TF17.0.

**Ready, not approved**

- **dome_nav I48 (decide, with a robot run):** the explorer gives up on a goal (20 s)
  before Nav2 tries to recover (30 s).
- **F23's TF23.6 (needs a go):** a `/stop` from the page cancels goals on the robot.
- **The I42 and I38 robot test**, in dome_nav's `current.md`. Missions now use the
  explorer's own settings; that has not run on the robot either.
- **F22**, `dm bag` (built, used once): `CAMERA=0` on the robot (TF22.3), then tests,
  README and spec (TF22.4).
- **F21's last steps**, `dm nav2` and `dm slam` (built and driven): TF21.0 (help
  screen), TF21.5 (`dm rviz` against the robot), TF21.7 (camera load), TF21.8
  (tests, spec, README).
- **F20's demo, TF20.8**, on the robot and the VM: all that is left of `dm`
  as the front door (built 2026-12-12). The robot moves in it.
- **F18**, voice in base: built, not demoed (TF18.5). Changed 2026-12-29: base
  speaks and runs the mission node (TF18.7) and, through dome_pad,
  `pad_buttons` (TF18.8, dome_pad F03); `pad.launch.py` only listens. Build
  `dome_voice`, `dome_pad` and `dome2` together, **on the VM too**, or its
  `station` starts a second `pad_buttons`.
- **F28**, camera detector off in `dm explore` and `dm nav2`: built, not run
  on the robot (TF28.2).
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

- **F02's TF02.2 and TF02.3** waited for one `/intent` handler. F23 built it
  (TF23.4, TF23.5); they now wait on its robot check.

### Chores

- `colcon test` on one sibling package. Unverified everywhere: on 2026-12-08
  the base stack was running, so nothing was rebuilt. Stop it, build one
  package (plain `colcon build`), then run `colcon test` on it.
- **Some sibling `current.md` files still have the old handoff heading** (dome_pad).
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

- **`uv` isn't on the Pi or the VM**; the test and ruff commands are in `notes.md`
  (*Tests and builds*), with the stale-type-support and Mac caveats.
- **Do not run a test suite while a stack is up** (see the status above).
- `package.xml` exec-depends on `dome_telemetry`, which isn't on the remote
  computer. `rosdep install` there will complain; `colcon build` won't.

### Blocked

- **Driving on a saved map waits on dome_nav F36's TF36.3** (was I13).

### Open issues

- Not filed: on 2026-12-20 Nav2's controller_server lost its heartbeat (4 s) and
  Nav2 shut down; seen once.
- I01: wheel/EKF odometry drifts a lot (`map → odom` reached about 1 m).
  Medium; next is a calibration drive, which no longer waits on I02.
- I03: `dm explore` starts a second stack while one runs; spoiled `low4`.
- I04: wheels spinning on a slippery spot turn the odometry. **Next (user): a short
  `dm bag` run over that spot;** then decide whether turning comes from the IMU alone.
- I02: the EKF stalls for up to 32 s while the Pi's Wi-Fi stalls. On 2026-12-17 it was
  much worse on 2.4 GHz. Next: the run above.

  listed 9 times with no explorer on the VM. Not seen on 2026-12-04. If it
  returns, run `pgrep -af explore` on the Pi.
