# I05 Two programs publish straight to `/cmd_vel`, bypassing `twist_mux`

**Priority**: not set

**Date Created:** 2026-12-18

## Symptom

`config/twist_mux.yaml` says `twist_mux` is the only publisher of
`/cmd_vel`, and that every source sends on its own `/cmd_vel_<source>`. On
2026-12-18, under `dm slam` on the robot, `ros2 topic info /cmd_vel -v`
listed three publishers:

| Publisher | Where from |
|---|---|
| `twist_mux` | as designed |
| `docking_server` | Nav2, started by `dm slam` |
| `teleop_twist_keyboard` | a keyboard teleop, started by hand |

Until the keyboard teleop started, `docking_server` showed as
`_NODE_NAME_UNKNOWN_`, because Nav2 runs in an isolated component
container.

**The keyboard teleop drove the robot.** Every `cmd_vel` topic was logged
from 17:29:44 for five minutes (`~/.dome/bags/cmdwatch-20261218-1729.log`).
For the first 80 seconds, all 582 messages on `/cmd_vel` came from it, with
nothing on `/cmd_vel_pad`: 0.266 m/s and 0.531 rad/s, the keyboard
teleop's defaults of 0.5 and 1.0 turned down six steps of 10%.

**`docking_server` sent nothing** in the five minutes. It only sends when
docking, which nothing asked for.

## Why it matters

- **A stop does not stop them.** The stop control and the `/stop` lock
  work inside `twist_mux`; a program publishing straight to `/cmd_vel`
  goes around both.
- **Two sources can fight.** Nothing chooses between `twist_mux`'s output
  and theirs; the motor driver takes whichever came last.

## Tests done

- The publisher list and the five-minute log above. Nothing else.

## Latest theory

- **`docking_server`:** its output is not renamed in the Nav2 launch, so it
  publishes on `cmd_vel`. Nav2's other outputs already are (the collision
  monitor sends to `cmd_vel_nav2`, which `twist_mux` reads). Renaming its
  output to `cmd_vel_nav` would put it through the velocity smoother and
  collision monitor like the rest. *Not checked against the Nav2 launch.*
- **The keyboard teleop:** started without a remapping. Run as
  `ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -r
  cmd_vel:=/cmd_vel_control` (or a new `keyboard` input in
  `twist_mux.yaml`), it would go through `twist_mux`. A `dm` target that
  starts it remapped would stop this recurring.
