# TF05 results

Run results and measurements for `TF05-launch-file-cleanup.md`, by step.

## TF05.1 — Run the experiments, then settle the decisions with the user

**Results so far (2026-11-17):**

- **E1 `d vi`: pass.** `dome_vision` reached `active`, and image and
  detections ran at 10 Hz. An empty `config` falls back to
  `$DOME_VISION_CONFIG` (`node.py:165`).
- **E2a `d c`: pass.** `behavior_manager`, `telemetry` and `spin_survey` all
  came up. Stopping the launch printed `ExternalShutdownException`
  tracebacks. That is fixed stack-wide; see the chore in `chores.md`.
- **E2b `d vo`: fail. Not demonstrated.** `voice_input` crashes with no
  `openwakeword` module; it is not installed and not declared in
  `package.xml`. `speech_output` runs and stops cleanly. The voice board is
  not installed. The launch has no hardware check, and ALSA still lists
  `seeed2micvoicec` with the board out.
- **E2c `d f`: pass.** `foxglove_bridge` 3.4.1 listens on 8765. It accepts
  only the `foxglove.sdk.v1` subprotocol, so older clients can't connect.
- **E2d `d y`: pass.** The Yellow Pad drove the robot; tested by the user.
- **E3 SLAM without Nav2 (`d b` + raw `slam_toolbox` launch): pass.**

  | Measure | Value |
  |---|---|
  | Load | 1.3 (startup peak 2.35) |
  | EKF `/odom` | 29.8 Hz, max gap 0.33 s |
  | `/scan` | 9.7 Hz |
  | `/map` | about 0.17 Hz |
  | `map → odom` | published |

  A `bl` SLAM-only option on `robot_map.launch.py` would cover this setup.
- **E3 re-run: `slam_toolbox` didn't always activate.** On Kilted it's a
  lifecycle node. In one of two starts, the reply to the launch file's
  configure request timed out (`failed to send response to
  /slam_toolbox/change_state`). Activate was never sent, so the node stayed
  `inactive` with no `/map` until activated by hand. Any `bl` launch that
  includes SLAM must make sure it reaches `active`.
- **The SLAM params copy is stale.** `dome_nav`'s
  `mapper_params_online_async.yaml` carries three keys that Kilted's
  `slam_toolbox` 2.9.0 ignores, including `message_queue_size`. The fix is
  to start again from Kilted's upstream file and re-test each change. That
  is tracked in `dome_nav` I13, not here. F05's SLAM-only option uses
  whatever params file I13 produces.
- **A sparse map is expected with little driving.** SLAM adds a scan only
  every 0.5 m or 0.5 rad of motion (`minimum_travel_*`) and redraws the map
  every 10 s. Beyond about 3 m, the ~455-beam scan's rays are more than one
  5 cm cell apart.
- **Still to do:** a live clean-stop check of the dome_control nodes.

- **E5 (to run):** `bl dome2 robot.launch.py --is_interactive`. The F04
  prompt never appeared under better_launch's UI (`ui=True` owns the
  terminal), so `--is_interactive`'s `click.confirm` questions may hang the
  same way. If they do, drop `--is_interactive` or launch without the UI.

A file or option is kept only if it passes here or already has a pass on
record.

**Re-tests after the Kilted upgrade (2026-11-18):** one subsystem at a
time, with the drivers up, and each stopped from the launch UI.

- **`d c`: pass, clean stop.** All three nodes came up and `/telemetry`
  published. Right after the launch, `ros2 node list` (through the daemon)
  showed only `/telemetry`; `--no-daemon` listed all three.
- **`d f`: pass, clean stop.** `foxglove_bridge` is now 3.5.0 and listens on
  8765, and Foxglove on the Mac connected.
  - The bridge logged `Failed to retrieve parameters from node '/ld19'`,
    probably when the client asked for them. Topics were not affected.
- **`d vi`: pass, but the stop floods the log.** The node reached `active`,
  and `/telemetry/oak` showed 9.96 fps.
  - Half a second after SIGTERM, depthai's USB read thread logged `F:
    usbPlatformRead … Cannot find file descriptor by key: 55` 4,103 times.
    Then the process exited, with no traceback.
  - None of the 11-13 to 11-17 vision logs has these lines.
  - The upgrade isn't the cause: the node loads pip depthai 2.32.0 from
    `/usr/local`, which the upgrade didn't touch.
- **`d b`: starts, but the data is untested.** `/battery_telemetry` came up
  and stopped cleanly.
  - The UPS I2C isn't connected yet, so the node logs `UPS telemetry
    unavailable: [Errno 121]` and publishes nothing.
  - Re-check `/telemetry/battery` once the UPS is connected.

## TF05.2 — Make package-level launch files match the convention

**Progress:**

- **dome_control: done** and passes TF05.6 (`9046e75`, not pushed).
  Header, usage and docstrings added. `spin_survey`'s params moved to
  `config/spin_survey.yaml` with the same values, plus
  `test_spin_survey_params.py`. The header-stamping hook was installed,
  since the repo had none. `remote.launch.py` is left for TF05.3.
  **Verified on the robot (2026-11-17)** with `--options "d c"`. All three
  nodes came up, and `spin_survey` got `--params-file
  .../share/dome_control/config/spin_survey.yaml`. `param get` showed
  `step_angle_rad` 0.5, `pass_count` 2 and `pass_offset_rad` 0.5. Ctrl-C
  stopped it cleanly.
- **dome_nav: done in code, not yet run on the robot.**
  - `robot_map.launch.py` was renamed to `robot.launch.py`, with
    `--mode slam` (the only mode for now), a required `--map_name`, and
    `--sim_time` (bool; it was `use_sim_time: str`).
  - **Nav2 is dropped.** The file starts `slam_toolbox` (upstream include)
    plus `slam_manager`, the setup E3 passed with.
  - **The activation stall is not fixed.** A check-and-activate helper was
    rejected as a kludge. The evidence is in dome_nav I13.
  - The README usage and dome2's `robot.launch.py` comment were updated, and
    the header hook was installed.
  - dome_nav's pytest: 241 passed. The 4 failures in
    `test_map_validation.py` were already there; they need a live stack.
- **dome_mission: skipped.** Its only file, `mission_explore.launch.py`, is
  a known exception, blocked on I13 and F19.
- **dome_semantic: done in code, not yet run on the robot (2026-11-17).**
  - `semantic.launch.py` was renamed to `robot.launch.py`, with the same
    arguments: `--map_name` (required), `--publish_every_n` and
    `--static_map_odom`.
  - `test_semantic_launch.py` became `test_robot_launch.py`. The header hook
    was installed.
  - References were updated in dome_semantic's config, tools, notes and
    TF33, dome_vision's README, F70 and F71, and dome_viz's TF01.
  - dome_semantic's pytest: 160 passed. `bl dome_semantic robot.launch.py
    --help` parses and lists all three arguments.
- **dome_telemetry: done in code, not yet run on the robot (2026-11-18).**
  - `robot.launch.py` kept its name and its no-argument entry. It gained the
    standard header with usage lines, a module docstring and an entry
    docstring.
  - The README was wrong: it said `gendrv.launch.py` starts the node. dome2
    actually starts it as the `battery` subsystem (`d b`), so the README now
    says that.
  - dome_telemetry's pytest: 45 passed. `bl dome_telemetry robot.launch.py
    --help` parses.
  - **There is no header hook.** dome_telemetry has no `.githooks/`
    directory.
- **dome_vision: done in code, not yet run on the robot (2026-11-19).**
  - `robot.launch.py` took in `dome_vision_ros.launch.py`'s arguments:
    `--config` (empty falls back to `$DOME_VISION_CONFIG`), `--depth`
    (default `true`) and `--enable_embeddings` (default `auto`). `perf` was
    dropped, since the node no longer declares it. `publish_raw` stays
    fixed at `False` (user's call).
  - **Fixed `--depth false` doing nothing.** The node's `depth` parameter
    is now an `auto`/`true`/`false` string, like `enable_embeddings`, with
    a regression test. Logged as a dome_vision chore.
  - `dome_vision_ros.launch.py` got the same `depth` type so it keeps
    working until TF05.3 deletes it. The README and dome_semantic
    references also wait for TF05.3.
  - dome_vision's pytest: 94 passed. `bl dome_vision_ros robot.launch.py
    --help` parses. TF05.6: 54 passed, 9 skipped, 17 xfailed.
- **dome_viz: done in code, not yet run on the VM (2026-11-19).**
  - `view.launch.py` was renamed to `remote.launch.py` (decision 1), with
    entry function `remote_launch` and usage lines in the header. Arguments
    are unchanged: `--sim_time`, `--host`, `--port`.
  - Updated: the Makefile (`view`, `replay`, and `stop`'s pkill pattern),
    `test_launch.py`, notes.md, dome2's `remote.launch.py` `LAUNCH_FILES`,
    `test_launch_profiles.py` and TF06.
  - `test_launch.py`: 8 passed on the Pi. **The full dome_viz suite needs
    the VM**, because the Pi has no `aiohttp`. `bl dome_viz remote.launch.py
    --help` parses. TF05.6: 112 passed in dome2's suite, 16 xfailed.
  - **The VM's install tree still has `view.launch.py`** after a rebuild.
    colcon doesn't delete renamed files. It was removed by hand on the Pi.
  - **VM: done (user report, 2026-11-19).** The steps were pull, build,
    remove the stale file, the full dome_viz suite, and `bl dome2
    remote.launch.py --options "v"`.
- **dome_voice: done (2026-11-19). The environment was verified on the
  robot; speech is not audible yet.**
  - `bl dome_voice robot.launch.py`, with the board and speaker in. The
    `env=` that better_launch passed to `speech_output` matched exactly: both
    piper paths from the shell, plus the fallbacks `PIPER_LENGTH_SCALE=1.0`,
    `SPEECH_GAIN=0.25` and `SPEECH_ALSA_DEVICE=plughw:0,0`.
  - An `/announcement` reached `speech_output`, which logged `Speech output
    failed: No such file` for the piper binary and kept running.
  - **The voice runtime isn't installed on the Pi.** The piper binary and
    model (gitignored in dome_control, now gone), `openwakeword` and its
    dependencies, `vosk` and its model, and the `hey_marvin` wake model are
    all missing. `voice_input` crashes on `openwakeword`, as in E2b. That
    is setup work, outside F05.
  - `robot.launch.py`'s five `os.environ.get(...)` defaults became literal
    `""`. The body reads the environment through `ENV_FALLBACKS`.
  - **Behaviour is unchanged.** Precedence is argument, then shell variable,
    then the old launch fallback. Those fallbacks differ from
    `speech_output`'s own defaults (gain 0.25 vs 0.35, length scale 1.0 vs
    1.25, device `plughw:0,0` vs `""`), so they were kept.
  - The header got usage lines, plus a module and an entry docstring.
  - New `test/test_launch.py`: 6 passed, covering the precedence, literal
    defaults and both nodes. The suite's other 5 failures were already there
    (dome_voice I01).
  - The header hook was installed. `bl dome_voice robot.launch.py --help`
    parses. TF05.6: 113 passed, 9 skipped, 15 xfailed.

## TF05.3 — Delete files that didn't make the cut

**Approved list and result (user, 2026-11-19):**

- **Group A, deleted:** `dome_control`, `dome_voice` and `dome_vision`'s `remote.launch.py`; `dome_nav`'s `nav_experiment`, `nav2_experiment_navigation` and `just_explorer`. dome_voice's `setup.py` listed its `remote.launch.py` by name and was fixed. References were updated in dome_nav's `current.md`, `tunable_parameters.md`, `simhowto.md`, `notes.md` and literate 07, plus the vision and voice literate docs.
- **Group B, deleted together with TF05.4's first bullet:** dome2's four wrappers (`dome_control`, `dome_vision`, `dome_voice`, `foxglove`). `LAUNCH_FILES` now points at `dome_control robot`, `dome_vision_ros robot`, `dome_voice robot` and `foxglove_bridge foxglove_bridge_launch.xml`. That file's default port is 8765, which the wrapper used to pass. `DOME_MODE` has no readers left.
- **Group C, deleted:** `dome_vision_ros.launch.py`. **dome_semantic's power test `oak` stage switched to `robot.launch.py`** (user's choice). `publish_raw` is now off there, so earlier `oak` baselines carried more load; `power_testing.md` says so.
- **dome2's README was rewritten**: the launch table, subsystems, Kilted, `bl` and `--symlink-install`. TF05.6's stale-reference test had caught it.
- **Install trees:** a clean `--symlink-install` rebuild of dome2, dome_control, dome_nav, dome_voice and dome_vision_ros removed 11 stale installed files. Every remaining launch file parses with `--help`.
- **Tests:** dome2 103 passed, 9 skipped, 4 xfailed (`dome2/gendrv`, `remote`, `robot`, and `inventory`, which waits on the `gendrv` → `drivers` rename in TF05.4). dome_semantic's power test: 7 passed.
- **Robot test passed (2026-11-19):** `d c`, `d vi`, `d vo` and `d f` all worked through the new direct entries, as the user reported. `d vo`'s `voice_input` still stops on the missing voice runtime (Blocked in `current.md`).

## TF05.4 — Point dome2's top-level launchers at package-level files

**Results:**

- **Wrappers replaced** by direct `LAUNCH_FILES` entries (with TF05.3).
- **`gendrv.launch.py` → `drivers.launch.py`** (decision 3), brought to the convention: header usage, module and entry docstrings, entry `drivers_launch`. dome_control's `gendrv` subsystem label is unrelated (it matches the `micro_ros_agent` process) and was left alone.
- **New `slam` and `semantic` subsystems** (decision 5): `dome_nav robot.launch.py` and `dome_semantic robot.launch.py`. Both start with `s`, so the tokens are `sl` and `se`, not decision 5's `s`.
- **Argument forwarding** (decision 2): `robot.launch.py` declares `sim_time` and `map_name`, `remote.launch.py` declares `sim_time`. No forwarding code: better_launch's `include` passes the top launcher's arguments to every included file, and a better_launch file keeps only the names it declares. Written into `stack/launch_conventions.md`.
- **`remote.launch.py`:** entry renamed `remote_launch`, `--sim_time` reaches dome_viz. No new remote subsystems were agreed.
- **Entry functions** renamed `robot_launch` and `remote_launch`; `robot.launch.py` got a module docstring.
- **Tests:** `NOT_YET_CONVERTED` is now empty. New `test_forwarded_args_reach_a_target_with_the_same_type` and `test_selection_args_are_not_target_args`. The inventory test now reads a **rename** verdict as the new name being present. The existence test was already there (TF05.6). dome2: 111 passed, 9 skipped.
- **Install:** the rename left a dangling symlink in `build/dome2`, which failed the build. A clean rebuild fixed it; all three launchers parse with `--help`.
- **Robot test (to do):** `d`, then `d b sl --map_name <name>` and `d b sl vi se --map_name <name>`.

## TF05.6 — Write the launch-convention test suite

**Progress:**

- **`test/test_launch_conventions.py` is written.** It covers every check
  below. With `/usr/bin/python3 -m pytest` the result is 49 passed, 9
  skipped (known exceptions) and 22 xfailed.
- **Unconverted files are strict xfails**, listed in `NOT_YET_CONVERTED`.
  Each F05 step removes the entries it fixes. A listed entry that starts
  passing fails the run, so the list can only shrink. The task is done when
  the list is empty.
- **The inventory test compares** each repo's files with the inventory rows
  whose verdict is keep, blocked or F06. So TF05.3 must also rewrite the
  renamed rows under their new names as **keep**.
- **The stale-reference check leaves out** `launch_inventory.md` and
  `launch_conventions.md`, which name deleted and planned files on purpose.
- **`colcon test` ran 0 tests in dome2; fixed 2026-12-04.** colcon uses
  pytest only if `setup.py` declares it as a test dependency; otherwise it
  falls back to unittest. `setup.py` now has `extras_require={"test":
  ["pytest"]}`, checked by `test/test_packaging.py`.
- **Done (2026-12-04):** `NOT_YET_CONVERTED` is empty, and both `pytest` and
  `colcon test` give 223 passed, 9 skipped (known exceptions).

## TF05.7 — Verify on the robot and the remote computer

### E5: `--is_interactive` (2026-12-04, VM)

Run as `bl dome2 remote.launch.py --preset viz --is_interactive True` in a
scripted terminal, on its own ROS domain, limited to the VM.

- **With the UI (the default): broken.** The first question appeared, then the
  UI took the keyboard. Enter and Ctrl-C did nothing; it had to be killed.
- **With `--bl-ui False`: works.** Accepting only `viz` started only `viz`, and
  it stopped cleanly. Declining everything started nothing and exited.
- **Control:** a refused launch under the UI, in the same terminal, showed its
  reason and quit by itself.

**Decision (user): remove `--is_interactive`.** Presets and options already
choose subsystems. Only the remote launcher was run; the robot's used the same
code.
