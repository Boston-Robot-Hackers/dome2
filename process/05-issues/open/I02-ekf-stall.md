# I02 EKF stalled for 10.65 s

Raised from `dome_semantic`'s TF33.0 robot run, 2026-11-12.

## Symptom

At 17:06:45 on 2026-11-12, `ekf_filter_node` logged "Failed to meet update
rate" and published nothing for **10.65 s**. Everything downstream of
`odom → base_footprint` stalls with it, including SLAM and the semantic
map's TF lookups.

## What has been checked

- Load, temperature, memory and throttling were all normal at the time.
- It happened once and hasn't been reproduced. Runs on 2026-11-13 didn't
  show it.

## Recurrence: 2026-11-17

During a `bl dome2 robot.launch.py --options "d f"` run, `ekf_node`
logged "Failed to meet update rate" three times:

- 20:22:45, took **2.35 s**
- 20:22:50, took **3.37 s**
- 20:22:53, took **1.48 s**

Log: `~/.ros/log/2026-11-17-20-20-12-397506-dome-R1-4425/launch.log`.

**Context at the time:**

- Load was about 0.6, 13 GB of memory was free, and `vcgencmd
  get_throttled` read `0x0`.
- No Foxglove client connection is logged, so foxglove_bridge had no
  subscriber.
- The top kernel thread was the Wi-Fi worker (`brcmf_wq/mmc1`).
- The kernel logged a lidar USB timeout earlier the same day (`cp210x
  ttyUSB0: failed set request 0x12 status: -110`, 17:10), in an earlier
  boot.

**What it looked like from outside:** in the same window the better_launch
TUI took a minute or more to respond to keys over ssh with `tmux -CC`. Keys
sent locally through `tmux send-keys` were handled at once. So that lag was
on the terminal/network path, and it may or may not share a cause with the
EKF stall.

**This weakens the slow-subscriber theory below.** No remote client was
attached to foxglove_bridge.

## Recurrence: 2026-12-11

While the user drove the robot by hand, `ekf_filter_node` logged "Failed to
meet update rate" 15 times between 16:52:41 and 16:57:02. Eleven were 9 to
19 s long, the longest **18.8 s**; the other four were 0.6 to 1.5 s.

Log: `~/.ros/log/ekf_node_1212_1797005153150.log`.

**The robot's network stalled at the same time:**

- A Claude session on the Pi sent nine requests to the internet from 16:54:19
  and got no reply. A request at 16:57:31, after the last EKF freeze, got none
  either before the reboot at 16:59.
- The log shows no WiFi disconnect or roam in that window. The last roams were
  at 16:28 and 16:30.
- `/joy` kept going quiet from 16:52:25, and a floor-image node fell from 34
  frames in 10 s to 2 or 3 in the worst stretches.

**Context at the time:**

- **RViz was connected over WiFi.** At 16:49 it was subscribed to a reliable
  topic on the robot; that it stayed connected is not confirmed. The same
  test node also offered two reliable camera image streams.
- The floor-image node's CPU time per frame barely changed (about 50 ms), so
  it was waiting, not short of CPU. The Pi was 81% idle in the ten minutes to
  16:50; there is no CPU sample from the freeze itself.
- The kernel log shows no undervoltage, memory or USB error.

**What it adds:** this fits a publish blocking on a stalled WiFi link. It does
not show why the link stalled: coverage, or the traffic to RViz. A logger has
written signal and ping to `~/wifi.log` each second since, with one lost ping
in its first 40 minutes. **Next:** repeat the drive with RViz closed, then
open, and compare.

## Theory

Unexplained. One suspect is a DDS publish blocking on a slow subscriber,
for example the laptop's RViz over Wi-Fi. If it recurs, note whether RViz
was connected, and check `ros2 topic hz /odom` and the EKF's input topics
at the time.
