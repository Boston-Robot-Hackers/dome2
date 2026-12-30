- [x] Fix `robot.launch.py`'s `options` param: `str | None` annotation broke
      `--options` (better_launch feeds annotations straight to
      `click.Option(type=...)`, which can't build an option from a union —
      crashed with `AttributeError: 'UnionType' object has no attribute
      '__name__'`). Changed to `options: str = ""`, treating empty string as
      "not provided". Regression test added:
      `test_launch_profiles.py::TestStartNavSignature`.
- [x] Added `battery` and `yellow` subsystems to `robot.launch.py`
      (`dome_telemetry/robot.launch.py` and `yellow_pad/yellow_pad.launch.py`)
      so battery telemetry and Yellow Pad joystick teleop can be toggled
      independently. Removed the telemetry include from `gendrv.launch.py`, so
      `drivers` no longer starts it. Added `exec_depend` on `dome_telemetry` and
      `yellow_pad` in `package.xml`.
- [x] URDF now generated from `config/dome3.durdf` (durdf source, copied from
      `~/durdf/examples/dome2.durdf`); `dome3.urdf` is regenerated, not hand-edited.
      Fixed the camera joint rpy (was `[-87.99, -8, -90]deg`, which rolled the
      image 8° and pointed ~2° up) to `[-95, 0, -90]deg` = 5° down (calibrated with horizon line), and set
      camera z to 0.075 (measured 2026-11-12: 13 cm forward, lens 14.5 cm above floor).
      Lidar joint now uses constants; moved to x -0.08, z 0.105 (measured
      2026-11-12: 8 cm behind centre, lens 17.5 cm above floor). Documented the origin
      (base_link = plate centre). Measured base geometry: plate top 7 cm above
      floor, wheels 7 cm diameter; wheel and caster now sit on the floor
      (previously sank into it). Moved the display-only
      laser post under the lidar.
- [x] 2026-11-16: Sync `.claude/` with the canonical `j3` kit and move the process folders under `process/`, matching the sibling packages. Added `.githooks/pre-commit` (header stamping), a `help`-only `Makefile`, and renumbered task steps to `TFNN.N` with `Date Created`.
- [x] `start_nav`'s `profile` default is the literal `""`, because `bl` parses the signature statically. Regression test: `TestLauncherSignature.test_defaults_are_literals` (covers `remote.launch.py` too).
- [x] 2026-11-17: Stack-wide: node `main()`s print an `ExternalShutdownException` traceback when their launch is stopped (Kilted rclpy raises it from `spin` on SIGTERM/Ctrl-C), and skip `destroy_node`. Fixed in 11 mains across dome_control (4), dome_mission, dome_nav (2), dome_telemetry, dome_vision, dome_viz, dome_voice: catch it with `KeyboardInterrupt`, then `destroy_node` + `rclpy.try_shutdown()`. Regression test `test_main_shutdown.py` in each package (fails on the old code). dome_viz's test can't run on the Pi (no `aiohttp`); run it on the VM. Live check 2026-11-17: `speech_output` stops cleanly. Committed and pushed in all 7 repos (2026-11-17). Live check 2026-11-17: the dome_control nodes (`d c`) stop cleanly. Still to do: run dome_viz's test on the VM.
- [x] 2026-12-02: `make pull` labels each package `CLEAN` (already up to date), `PULLED` (new commits) or `FAIL` instead of `ok`; `make clone` still says `ok`. Test: `TestSummaryLines.test_line_label`.
- [x] 2026-12-03: `remote.launch.py`'s `viz` passes `teleop: True` to dome_viz, so `--options "viz"` and `--preset viz` include the page's drive arrows (user request). Test: `TestRemoteLaunch.test_remote_subsystems`.
- [x] 2026-12-03: Synced `.claude/` with the j3 kit (b59b667): 12 files, including the new `/literate`; `settings.json` stays dome2's own. Task template updated, and the open task files (TF02, TF05, TF06, TF11) converted to the top `## Status` table, with long results moved to `process/04-tasks/results/`. No test: documents only.
- [x] 2026-12-08: Converted the finished task files in `process/04-tasks/done/` to the same `## Status` table (j3's rule applies format changes to the archive too): TF01, TF03, TF04, TF07, TF08, TF09, TF10. No test: documents only.
- [x] 2026-12-03: A refused selection logs its reason *after* better_launch's banner (the `BetterLaunch()` constructor prints it) and boxed in two rules of stars, so the reason is the last thing on screen instead of scrolling away (user request, from TF11.10). Tests: `TestLaunchSubsystemsRefusals.test_reason_is_logged_before_the_shutdown`, `TestBoxed`.
- [x] 2026-12-07: `make base-stop`, `base-start` and `base-status` for `dome-base.service`, so base can be stopped for a sim run without killing its processes, which leaves the service `failed` (user request). README *Starting base* lists them. Test: `test_make_help_lists_the_service_targets`.
- [x] 2026-12-08: `make backlog` on a badly formatted rank block printed a Python traceback (`RankFileError`). `main` now prints the one-line reason to stderr and exits 1. Test: `test_main_reports_a_bad_rank_block_without_a_traceback`.
- [x] 2026-12-08: Moved the power load test here from dome_semantic: `tools/power_load_test.sh`, `tools/power_summary.awk`, `test/test_power_load_test.py`, `process/02-doc/power_testing.md`. Run it as `src/dome2/tools/power_load_test.sh` from `~/ros2_ws`. Paths updated in dome_semantic (`notes.md`, `current.md`, `spec.md` lost *Support tooling*), dome_vision (`current.md`, `load-reduction.md`, TF69) and `stack/launch_inventory.md`; archived feature, task and history files keep the old paths. The script itself was not run after the move; its 7 unit tests pass.
- [x] Reorganize the Makefile (2026-12-10): sections shown in `dm help` (repos, base service, sim, map page), shared settings at the top, scaffold leftovers removed. No target or recipe changed.
- [x] 2026-12-10: `config/dome3.urdf`: camera pitch 5.0 → 4.0 degrees down (`camera_link` joint rpy). The old value was fitted with a wrong focal length (dome_vision I08); floor fits now give 3.9 to 4.15, and the lens height (145 mm, tape) matches the URDF. `config/dome3_sim.urdf` changed to match (`test_sim_urdf.py` requires it). Takes effect when base is next started.
- [x] 2026-12-16: `tools/wifi_log.sh`, started by cron on the Pi, logs a ping to the router every second and the Wi-Fi link every 10 s to `~/wifi-log/` (user request, for I02). No automated test: it needs the live network; checked by running it under cron and killing it.
- [x] 2026-12-16: `systemd/dome-base.service` waits up to 60 s for a network address before starting base. At the 2026-12-15 boot, base started about 25 s before Wi-Fi had its address, so its nodes announced themselves only on loopback and the map page's lights stayed grey. Tests in `test/test_base_service.py`. Takes effect after `dm base-install` on the robot; not yet checked at a real boot.
- [x] 2026-12-30: corrected the statements that the base keeps its last command when `/cmd_vel` falls silent (review R64). Measured on the robot: the firmware stops it, with odometry at zero about 0.5 s after the last command. The fact is now in `process/02-doc/notes.md` (*The velocity gate*); `dome2/drive_pattern.py`'s docstring is reworded, and `TF14-results.md` and `F14-master-stop.md` carry a dated correction. No code or behaviour changed, so no test.
