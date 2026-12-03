# TF11 results

Run results and measurements for `TF11-launch-presets.md`, by step.

## TF11.10 — Verify on the robot and the VM

### Results so far (Pi, 2026-12-02, after a rebuild)

- `bl dome2 robot.launch.py --preset bogus`: **refused.** Printed "Preset
  'bogus' is unknown", the activities, the services and the 12 robot
  subsystems, then "Shutdown requested: nothing launched".
- `bl dome2 robot.launch.py --options "zz v"`: **refused**, same shutdown.
  (Run without the `d` of demo step 2, so that nothing could start even if
  the check had been wrong.)
- Both were run from a non-terminal shell. Still to do, by the operator in a
  real terminal: demo steps 2 to 5 and the services-in-their-own-launch run.

### Operator runs in a real terminal (Pi, 2026-12-03)

- **Demo step 2, `--options "d zz v"`: refused.** Reported "Option 'zz' is
  unknown" and "Option 'v' is ambiguous: matches vision, voice" together,
  then the presets and the 12 subsystems, then "Shutdown requested: nothing
  launched". Drivers did not start.
- **Finding:** the error prints *before* better_launch's start banner
  (about 30 lines), so it scrolls out of view. The last thing on screen is
  only "nothing launched".
- **Demo step 3, `--preset explore` with no map name: refused.** Printed
  "slam, explorer need --map_name <name>", then "Shutdown requested: nothing
  launched". Same finding: the error is above the banner.
