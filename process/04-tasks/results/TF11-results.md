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
