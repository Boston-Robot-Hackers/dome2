# History — dome2

Archived entries from `current.md`'s Recent completions, oldest work moved
here to keep `current.md` focused on what's recent and relevant.

- 2026-12-30: **Review follow-up R64.** The statements that the base keeps its last
  command were wrong for the real robot and are corrected; the measurement is in
  `notes.md`.
- 2026-12-28: **F26, `dm discover`, built** and run on the robot the next day; status
  in `TF26`. `dm slam` starts the camera with detection off (TF26.5).
- 2026-12-17: **F23 up to TF23.5: one handler of `/intent`.** TF23.0's decisions
  recorded in dome_mission's F08 and TF08. `/intent` is a typed message in the new
  package `dome_mission_msgs`; `mission_node` handles all of it: a stop that cancels
  every goal, 90° turns through Nav2's `Spin`, spoken answers, pose from TF. dome2
  starts it wherever it starts voice; `mission_explore` and `robot_explore` launch
  files deleted. TF23.1 and TF23.2 passed on the robot.
- 2026-12-17: **Whole-stack code review, and its bugs fixed.** Lost goal cancels (new
  `dome_common.SingleGoal`, used by dome_nav and dome_mission), saved maps overwritten,
  camera pictures stamped 120 ms late, and silent voice failures. `tools/image_lag.py`
  measures the camera's lag from a bag. One robot run (`thu03`): a stop in mid-drive
  cancelled the goal and the map was saved. F24 filed for the cleanup.
- 2026-12-17: **Architecture review; F23 started.** The whole stack was reviewed for
  boundaries, duplication and consistency; F23 retires dome_control in steps.
  TF23.1: dome_voice no longer imports dome_control. TF23.2: `dm pattern` drives
  test patterns for calibration, and the Makefile's logic moved into programs in
  `dome2/`. TF23.3: new package `dome_common`; dome_nav I41 closed. Tried on a
  simulated base only.
- 2026-12-16: **I02 reopened; base waits for Wi-Fi.** The EKF stalled for up to 32 s
  while the Pi's Wi-Fi was stalled. `tools/wifi_log.sh` logs the link around the
  clock. The base service waits up to 60 s for a network address.
- 2026-12-15: **Literate docs rewritten; `LOW` on by default.** New literate
  prompt, synced to `j3`, the DOME repos and metawtf. Every doc here cleaned to
  it; new docs 07 (startup soak), 08 (Makefile, split out of 05) and X01
  (`save_map`). `dm explore` marks low things unless `LOW=0`, after dome_nav F37
  closed; dome_nav F54 (flat clutter) deferred. I02 (EKF stalls) deferred by the
  user. I03 filed. F19's six questions answered (TF19.0). The whole backlog
  ranked in `stack/backlog-rank.md`.
- 2026-12-13: **Six "do now" issues closed; `dm` gained options.** Slam and Nav2
  now start reliably (30 of 30 on the robot), the camera stops cleanly and shows
  in RViz, and the explorer stays away from failed goals. `dm explore` takes
  `LOW=1` and `CLUTTER=1`; `dm go` became `dm explore-start`; `dm clear-costmap`
  is new. `tools/startup_soak.py` counts start-up failures. The first full run
  with `LOW=1` found false depth marks (dome_nav F37).
- 2026-12-12: **Issue triage; F19 written.** The robot's 51 EKF logs were
  searched: stalls over 1 s on four days in December, up to 27.4 s, probably
  WiFi. I02 moved to rank 1; I01 left open. The closed dome_nav I33 left the
  ranking and `current.md`. F19 (launch names and the make tidy) written from
  F18's notes, not approved.
- 2026-12-10: **F06 closed; literate docs regenerated.** TF06.10 done by
  the user. Docs 00, 01, 03, 04, 05 updated and `06-simulation.md` written;
  chapter 01's argument section and composition diagram corrected.
  `vm_sim.launch.py`'s usage comment points to `make sim`.
- 2026-12-10: **F06 built: the whole stack runs in Gazebo on the VM.**
  Decisions (a)–(d) taken (sim URDF copied into dome2 with a parity test;
  Gazebo inline in `vm_sim.launch.py`, nav from dome_nav's units; the sim's
  own `twist_mux`; a separate `sim` argument in dome_nav). Stages 1–6 run
  and recorded (TF06.0–.9, .11, .12); dome_nav's six `sim_*` launches
  deleted, breaking `mission_explore`'s sim mode. New `house` world (25 of
  28 goals in 12 min). dome_viz gained `--replay`, so the page's arrows
  drive the sim. `dm sim` / `dm sim-explore`. F17 rescoped to a camera in
  sim and approved; F18 (voice in base) written with notes on a wider
  launch/make tidy. dome_nav: F52 (faster on long goals) written, I35
  filed, I24 given evidence. The Makefile reorganized into sections.
- 2026-12-09: **F06's `twist_mux` decision given evidence, and F17 written.**
  `twist_mux` was tried by hand against a running sim on the VM: the page's
  drive path works through it, the sim has no command watchdog (Gazebo
  latches the last command), and the mux needs `use_sim_time: True`. Results
  in `process/04-tasks/results/TF06-results.md`, durable facts in
  `notes.md`. F06 gained a fourth decision and a driving stage; **F17** (the
  rest of the stack in sim: mission, vision and voice) was written, not
  approved.
- 2026-12-08: **Cleanup pass.** Archived task files converted to the
  `## Status` table; `make backlog` reports a bad rank block in one line;
  the power load test moved here from dome_semantic; literate docs 02, 03
  and 05 brought up to date; `.claude/` synced with `j3` in every package;
  pytest declared in nine packages' `setup.py`; dome_viz F08's tests written.
- 2026-12-07: **F15 closed** (stack backlog). TF15.8's demo passed on the
  Pi: counts match the folders (38 features, 25 issues, 10 packages), the
  order follows the rank file, a closed ID gets a `CHECK` line, and `/start`
  in dome_nav shows the table. The VM was not run; the user accepted it on
  the Pi's result. F15's block was deleted from the rank file.
- 2026-12-05: **F14 closed.** TF14.5–TF14.7: the topic rule in the docs
  (README *Driving*, spec, `stack/`, and dome_pad/dome_control/dome_nav's
  docs); `test_cmd_vel_gate.py` and `make check-cmd-vel`; the demo passed on
  the robot. twist_mux had to be installed on the Pi (`ros-kilted-twist-mux`).
  dome_control now publishes `/cmd_vel_control` in code, so its CLI obeys
  the stop. Build rule changed: plain `colcon build`, never `--symlink-install`.
- 2026-12-05: **F14 TF14.0–TF14.4**: twist_mux in base (`config/twist_mux.yaml`,
  started by `drivers.launch.py`); dome_viz F06 (Stop/Release, arrows on
  `/cmd_vel_page`); dome_pad, dome_control and dome_nav remapped onto their
  own inputs. Nav2's input renamed to `/cmd_vel_nav2`.
- 2026-12-05: dome_nav's F40 (`--unit` → `--options`) closed as obsolete
  (user): dome2 no longer has `--options`. Moved to dome_nav's `deferred/`.
- 2026-12-05: **F13 closed.** The base boot service runs on the Pi; its
  first install failed (`bl` not found; the workspace wasn't sourced) and
  the fixed unit passed every check. Results in
  `process/04-tasks/results/TF13-results.md`.
- 2026-12-05: README.md reorganized: setup first, then running the robot,
  then how it works.
- 2026-12-05: TF13.7 done: `dev` and `explore` pass on the robot, and the
  pad drives from base. F05 closed (user), covered by TF13.7.
- 2026-12-05: the pad's driving moved into `base.launch.py`, so the pad
  drives in every activity as the map page's arrows do; `pad.launch.py`
  keeps control and voice (F13, user's call).
- 2026-12-05: TF13.7 robot runs: `pad`, `semantic` and `station` pass.
  `pad` first failed on stale dome_control type support; a clean rebuild
  fixed it.
- 2026-12-05: literate docs regenerated for F13; `literate.pdf` deleted.
- 2026-12-05: F13 built (88cbc91): one launch file per activity (`base`,
  `explore`, `semantic`, `pad`, `dev`, `station`), base as a boot service
  (`systemd/dome-base.service`, `make base-*`). Replaced the robot/remote
  launchers, F11's presets and F12's `do.yaml` design (deferred). Docs in
  eight sibling repos updated, one commit each.
- 2026-12-04: `--is_interactive` removed from both launchers. Its questions hang
  under better_launch's UI (F05's E5, TF05-results).
- 2026-12-04: README.md checked against every launch file it names. Fixed: the
  pad's rosbridge is on the robot (since 2026-12-01), what `--is_interactive`
  asks, environment variables, prerequisites, and how to start exploring.
- 2026-12-04: README.md and stack/README.md no longer overlap. Launch usage is
  in the first, stack-wide facts in the second; a test matches the README's
  subsystem tables to `LAUNCH_FILES`.
- 2026-12-04: TF05.5 done, stack README and spec match the launch convention.
  `dome_nav` and `dome_nav_msgs` are registered as `both`, because
  `explore-split` runs the explorer on the remote computer.
- 2026-12-04: TF05.6 done. `colcon test` ran 0 tests because `setup.py` did
  not declare pytest; it now runs the full suite (`test/test_packaging.py`).
- 2026-12-04: F11 done, launch presets and strict checking of presets and
  options. Refusals, the robot and VM halves of `explore-split voice viz`,
  and services in their own launch all passed; see
  `process/04-tasks/results/TF11-results.md`.
- 2026-12-03: a refused launch logs its reason after better_launch's
  banner, boxed in stars (b6fabf6, chore).
- 2026-12-03: voice runs on the Pi (heard during TF11.10); the "voice
  runtime missing" blocker of 2026-11-19 is closed.
- 2026-12-03: `.claude/` synced with the j3 kit (b59b667), adding
  `/literate`. Open task files moved to the top `## Status` table, with
  long results in `process/04-tasks/results/` (chore).
- 2026-12-03: remote `viz` turns on dome_viz's drive arrows (dea7a93, chore).
- 2026-11-22: F09 done, the Yellow Pad as `dome_pad` (repo
  `Boston-Robot-Hackers/dome_pad`, was `yellow_pad`, now archived); `pad`
  subsystem on both launchers. Confirmed on the robot and VM; see TF09.
- 2026-12-02: `make pull` prints `CLEAN`/`PULLED`/`FAIL` per package
  instead of `ok` (chore).
- 2026-11-23 to 2026-12-02: F10 per-entry launch args done.
  - `LAUNCH_FILES` entries may carry fixed args, e.g.
    `("dome_nav", "robot.launch.py", {"unit": "nav2"})`; placement rule in
    `stack/launch_conventions.md`.
  - TF10.6 verified: slam + Nav2 on the robot, explorer on the VM, each
    started once.
- 2026-11-19: F05 TF05.4 and F08.
  - **TF05.4:** `gendrv.launch.py` → `drivers.launch.py`; new `slam` (`sl`)
    and `semantic` (`se`) subsystems; `--sim_time` and `--map_name` reach the
    subsystems through better_launch's own argument passing, with two new
    convention tests. All three dome2 launchers now meet the convention, so
    `NOT_YET_CONVERTED` is empty. Not yet run on the robot.
  - **F08:** `make status-repos` prints `CLEAN`/`DIRTY` per registered repo.
    `commit-push-repos` was built and dropped at the user's request.
- 2026-11-19: F05 TF05.3 deletions, F07 config convention, dome_voice F02.
  - **TF05.3:** deleted the four dome2 wrappers (`LAUNCH_FILES` now names
    each package's file directly), `remote.launch.py` in dome_control,
    dome_voice and dome_vision, `dome_vision_ros.launch.py`, and dome_nav's
    three experiment files. The power test's `oak` stage now runs vision's
    `robot.launch.py`. **Robot test passed** for `d c`, `d vi`, `d vo` and `d f`.
  - **F07 (`stack/config_conventions.md`):** config is `<pkg>/config/<subject>.yaml`,
    passed by the launch file via `bl.find`. No config-path env vars:
    `DOME_VISION_CONFIG` and `DOME_VOICE_CONFIG` were removed from the nodes
    and from `rosutils`. The tmux server had kept the old values.
  - **dome_voice TF05.2 and F02:** `robot.launch.py` converted; the tuned
    table that the YAML had silently replaced is gone, and `voice.yaml` now
    holds every robot value under a strict pydantic model. The voice runtime
    isn't installed on the Pi, so only the config path was verified there.
  - **`--symlink-install`** is now the build command. dome2, dome_control,
    dome_nav, dome_voice and dome_vision_ros were rebuilt clean with it.
  - dome2's literate docs 00 to 04 were rewritten for the direct entries;
    X01 (foxglove wrapper) was deleted.
- 2026-11-19: F05 TF05.2, dome_viz.
  - **`view.launch.py` became `remote.launch.py`**, with entry function
    `remote_launch` (TF05.1 decision 1). Updated: dome_viz's Makefile, test,
    notes and literate X02; dome2's `remote.launch.py`, its profile test,
    TF06 and literate 04. It left `NOT_YET_CONVERTED`.
  - Verified on the Pi only: `test_launch.py` and `--help`. The rest of the
    suite needs `aiohttp`, which only the VM has.
- 2026-11-19: F05 TF05.2, dome_vision, plus robot tests.
  - **dome_vision's `robot.launch.py`** took in `dome_vision_ros.launch.py`'s
    arguments (`--config`, `--depth`, `--enable_embeddings`), dropped the
    dead `perf`, kept `publish_raw` fixed off, and left `NOT_YET_CONVERTED`.
  - **`--depth false` now works.** The node's `depth` parameter became an
    `auto`/`true`/`false` string. Verified on the robot: `/oak/depth` is
    gone with `false` and back by default.
  - **`d b` re-check done** (user report). **dome_vision I06** was opened
    for the depthai log flood on stop.
  - **A UI stop aborted the vision node** in depthai (`std::terminate`).
    The likely cause is that `on_deactivate` never runs on SIGTERM. Logged
    as an open dome_vision chore.
  - **After the user rewired the power, `nn_threads` went back to 2**, with
    EXT5V at 5.19 V (was 4.974 V) and no undervoltage. Recorded in dome_vision
    I02.
  - **dome_viz chore:** "Robot not connected" showed while the camera image
    was arriving, which contradicts `view_state`'s `any(...)` rule.
- 2026-11-18: F05 TF05.2, dome_telemetry, and dome_telemetry's move to j3.
  - **dome_telemetry's `robot.launch.py`** got the standard header, usage
    lines and docstrings, and left `NOT_YET_CONVERTED`.
  - **Wrong "launched with gendrv" claims were fixed** in its README,
    CLAUDE.md, spec and two literate docs. Since a017b05 the node has been
    dome2's `battery` subsystem.
  - **dome_telemetry now uses the j3 layout**: its docs are under `process/`,
    its `.claude` is synced from j3, and it has the header hook.
  - **j3 gained the feature `Date Created:` rule.** dome2's `process.md` was
    re-synced.
  - **dome_semantic's literate doc** `14-semantic_launch.md` became
    `14-robot_launch.md`.
  - The installed `robot_map.launch.py` is gone, cleared by the rebuild
    after the upgrade.
- 2026-11-18: Kilted apt upgrade and the shutdown fix's last check.
  - **The Pi and the VM were upgraded** (2026-11-17). The Pi now has Fast
    DDS 3.2.5 and foxglove_bridge 3.5.0. The pre-upgrade snapshot is
    `~/kilted-before-2026-11-17.txt` on the Pi.
  - **slam_toolbox activated in all 4 starts after the upgrade**, through
    `bl dome_nav robot.launch.py --mode slam`. Before the upgrade, 4 of 31
    had stalled. Four starts can't show a fix; details are in dome_nav I13.
  - **The errors seen in one run came from shutdown**, not startup:
    `slam_manager` tries a lifecycle transition while it is being shut down.
  - **dome_viz's `test_main_shutdown.py` passed on the VM.** That was the last
    check of the stack-wide clean-shutdown fix.
  - **Subsystem re-tests after the upgrade:**
    - `d c`, `d f` (bridge 3.5.0) and `d vi` passed.
    - `d b` starts, but its data waits on the UPS I2C being connected.
    - `d vi`'s stop floods the log with depthai USB read errors.
    - Details are in TF05.1.
- 2026-11-17: F05 TF05.1 settled.
  - **TF05.2:** dome_control is done and verified on the robot (`--options
    "d c"`; `param get` showed the YAML values). dome_mission was skipped
    (blocked). dome_nav's `robot_map.launch.py` became `robot.launch.py
    --mode slam` with no Nav2.
  - **dome_semantic was converted late the same day.** `semantic.launch.py`
    became `robot.launch.py` and ran on the robot with `--static_map_odom
    true`.
    - On that bench run, two cans at about 5 m became five targets. This is
      logged in dome_vision I04 (a recurrence) and the new dome_semantic I01.
  - **TF05.6** convention test written early, with strict xfails for
    unconverted files.
  - **Header-stamping hook** installed in dome_control and dome_nav.
  - **dome_control's unused `mapper_params*` copies** were deleted.
  - **`control.yaml` was looked into, then parked.** Only `simple_cli`'s
    `config set` rewrites it. The options were: seed it from the repo copy
    if missing, or keep defaults in share with overrides in `~/.dome`
    (dome_nav's `write_config` works this way). `launch_templates` should
    move out either way.
  - **slam_toolbox stall:** the evidence went to dome_nav I13. Starting it
    with `bl.node(lifecycle_target=ACTIVE)` was ruled out, because
    better_launch's transition `call()` has no timeout and would hang.
- 2026-11-17: F05 TF05.0 done: `stack/launch_inventory.md`. Two-level launch
  rule decided and added to the spec. Sim declared untested; F06 (sim on the
  VM) drafted.
- 2026-11-17: F04 closed. With no `--options` and no profile env var, the
  launchers log the subsystems and call `BetterLaunch().shutdown()` (exit
  status 0). Two earlier versions failed on the VM under better_launch's UI:
  `click.prompt` never appeared, and `sys.exit(1)` ended only the UI's worker
  thread. Verified clean on the VM.
- 2026-11-17: F05 drafted (consistent launch files; first drafted as F04,
  renumbered after the remote's F04). Robot experiments E1–E3 run; results
  are in TF05.1. Convention rule added: all DOME launch files use
  better_launch. Stack-wide `ExternalShutdownException` shutdown fix committed
  and pushed in 7 repos. SLAM params and activation findings added to
  `dome_nav` I13.
- 2026-11-16: F04 built — launchers ask for subsystems instead of raising
  when neither `--options` nor the profile env var is set. Manual TF04.3
  pending. Also `chmod +x` on `dome2/launch_options.py` and
  `dome2/subsystem_launcher.py` (ruff EXE001).
- 2026-11-16: F03 closed — dome2 is the stack hub: `stack/packages.yaml`
  (12 packages), `make clone` / `make pull`, `remote.launch.py` (viz),
  shared launcher modules, `stack/README.md`. Verified on robot and VM.
- 2026-11-16: `.claude/` synced with the `j3` kit; process folders moved
  under `process/`; task steps renumbered `TFNN.N`; header-stamping
  pre-commit hook and Makefile added.
- 2026-11-05: Chore: `battery` and `yellow` subsystems in
  `robot.launch.py`; telemetry taken out of `drivers`. Base robot for power
  and semantic tests is `bl dome2 robot.launch.py --options "d b"`.
  `ruff format --check` flags 4 older files, left alone.
- 2026-08-05: Checkpoint — `.claude/` process rework, fixed nav-removal
  test regression, cleared ruff debt, `ruff.toml` added for the one
  deliberate LOG015 exception.
- 2026-08-04: Drafted F02/TF02 — full-stack smoke test (4 stages: drivers,
  control, nav, mission), not started.
- 2026-07-08: Checkpoint — tests pass, literate docs updated, stale
  mode-gate docs removed.
- Bootstrap scaffold created (LICENSE, spec.md, current.md, notes.md,
  process folders).
- Prior session: skip gated subsystem launches cleanly.
- Prior session: codereview v3.1, /start command, CLAUDE.md, how_to_be
  wired.
