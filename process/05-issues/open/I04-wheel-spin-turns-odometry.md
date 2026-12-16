# I04 Spinning wheels turn the odometry while the robot stands still

**Priority**: not set

**Date Created:** 2026-12-16

## Symptom

Run `firstfloor3` (2026-12-16, bag `~/.dome/bags/firstfloor3-20261216-1729`). The user saw
the wheels spin without moving the robot, because of the surface. `/odom` went on
turning and creeping forward. Error against scan-to-scan matching of the lidar:

| When | Heading error |
|---|---|
| 17:36:00 to 17:36:20 | about 38 degrees |
| 17:40:00 to 17:40:40 | about 65 degrees |
| the whole run | about 150 degrees |

Slam recovered, and the map came out good. Several of its corrections were about 21
degrees, at the limit of its search (`coarse_search_angle_offset`, 0.349 rad).

## Theory, not tested

`config/ekf.yaml` fuses the turn rate from both the wheels (`odom/unfiltered`) and the
IMU (`imu/data`). A gyro is not fooled by spinning wheels, so either the wheels
outweigh it or it was wrong too. The bag holds neither raw signal, so this is open.

## Next

1. **Record a short run over the slippery spot** with `dm bag`, which now records both raw
   signals. Write down what the surface is.
2. **Compare three turn rates** while the wheels spin: wheels, IMU, lidar. Read both
   covariances too.
3. **If the IMU is right**, take turning from the IMU alone: the wheels' yaw-rate entry in
   `odom0_config` becomes `false`. Forward slip would remain.

Related: I01 (odometry drift; wheel spin may be part of it, not checked), dome_nav I44.
