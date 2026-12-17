# I02 The EKF stalls, for up to 27 s

Raised from `dome_semantic`'s TF33.0 robot run, 2026-11-12.

## Symptom

At 17:06:45 on 2026-11-12, `ekf_filter_node` logged "Failed to meet update
rate" and published nothing for **10.65 s**. Everything downstream of
`odom → base_footprint` stalls with it, including SLAM and the semantic
map's TF lookups.

## What has been checked

- Load, temperature, memory and throttling were all normal at the time.
- Runs on 2026-11-13 didn't show it. It has come back since; see below.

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

## Log survey: 2026-12-12

All 51 EKF logs on the robot were searched for "Failed to meet update rate".
26 have it. In 21 of those, every delay is under 1 s. The other five hold the
long stalls:

| Run | Stalls over 1 s | Longest | Pi idle, 10-min average | Power, before and during |
|---|---|---|---|---|
| 12-05, 13:23 to 13:24 | 7 | 9.4 s | 91% | no use: near zero, probably charging |
| 12-06, 20:27 to 20:32 | 12 | 3.0 s | 70 to 72% | not compared |
| 12-06, 20:35 to 20:40 | 21 | 23.4 s | 70% | 8.6 W, 10.0 W |
| 12-09, 16:04 to 16:06 | 10 | 27.4 s | 82% | 8.5 W, 7.5 W |
| 12-11, 16:52 to 16:57 | 14 | 18.8 s | 81% (the 10 min *before*) | 10.5 W, 10.6 W |

Logs, in `~/.ros/log/`: `ekf_node_19034_1796488569324`,
`ekf_node_4227_1796606786067`, `ekf_node_8235_1796607321336`,
`ekf_node_1101_1796848141475`, `ekf_node_1212_1797005153150`.

**Effect on navigation:** during the 12-09 stalls Nav2 logged *"Robot pose is
not available"* and aborted its goal.

**WiFi:** the last 12-09 stall ended at 16:06:19. In that same second the
robot associated with an access point and got its address back. The system
journal shows no WiFi event in the other episodes.

**Is it high load on the Pi?** Probably not, for the long stalls:

- On 12-05 and 12-09 the Pi can't have been maxed out for the whole episode.
  That alone would use more CPU than the 10-minute average shows.
- Power draw did not rise during the 12-09 and 12-11 stalls.

Load is not ruled out for the rest:

- The short delays fit brief CPU contention. They have not been matched to
  load.
  Suspects, from a run with voice on 2026-11-22 (updates of 40 to 300 ms):
  `voice_input`'s wake word and speech-to-text, and Piper.
- 12-06 was the busiest episode: 5-minute load average about 3.7 on 4 cores,
  and over 100 delays of 0.2 to 1 s in the 20:35 run.
- There is no second-by-second CPU record, so one maxed-out core can't be
  excluded.

## Theory

**Probably two problems. Neither is proven.**

- **Long stalls (over 1 s):** a DDS publish blocking on a stalled WiFi link,
  for example to RViz on another computer.
- **Short delays (under 1 s):** possibly CPU load.

## Triage (2026-12-12): do as soon as possible

**Decided (user).** It takes away the robot's position for seconds at a time,
and it keeps coming back.

**Next step, a test with the robot still:**

1. Each second, log CPU use per core and the state of the EKF's threads.
2. Interrupt WiFi with RViz closed, then with RViz open.
3. Read the thread state during a stall. *Sleeping* means the EKF is waiting
   on something, such as a publish. *Ready to run* but not running means load.

**If WiFi is the cause:** try a DDS setting that keeps a slow link from
blocking the publisher. Not chosen or tried yet.

## Deferred (2026-12-15)

**Decided (user): deferred, to see whether it keeps happening.** The
WiFi-off test, and a proposed `tc netem` plus stack-trace test, were both
judged too complicated for now.

If it comes back, record the episode here (date, longest stall, whether RViz
was connected over WiFi) and reopen it.

## Recurrence: 2026-12-16, reopened

**Decided (user): reopened.** During an explore run with map `i42` (started
08:58, with the camera and a bag recording), `ekf_filter_node` logged eight
delays over 1 s between 08:59:44 and 09:03:09, the longest **31.7 s**.

**The WiFi link was stalled at the same time.** `~/gwping.log`, the Pi's own
ping to the router each second, shows:

| Time | Pings to the router |
|---|---|
| 08:51 to 08:53 | many lost |
| 08:54 to 08:57 | none lost, up to 0.7 s late |
| 08:58 to 09:05 | mostly lost, replies up to 75 s late |
| 09:06 to 09:07 | recovering |

- **The user could not reach the Pi** by ssh or ping for over 5 minutes. Late
  ping replies on the Mac arrived together, so packets were queued, not only
  lost.
- **The run did not start it.** Pings were failing at 08:51, before the launch,
  and the stall went on for about 3 minutes after the run ended at 09:02.
- **WiFi never disconnected.** One access point for 22 hours; signal -64 dBm
  afterwards, not recorded during the stall.
- **The Pi was not loaded:** 88% idle from 08:50 to 09:00, no throttling, 14 GB
  free (read afterwards).
- Whether RViz was connected is not known.

**Effect:** the final save of map `i42` failed, and nodes reported no pose in
`odom`. The run is not a valid test.

**What it adds:** strong support for the WiFi theory of the long stalls. It
does not show whether the Pi's radio or the router and its channel is at fault.

**Next:** in the next outage, ping the router from the Mac over WiFi. If the Mac
loses it too, suspect the router or channel; if not, the Pi's radio or
reception.

**The eero changed channel by itself** at some point between 2026-12-15 10:36
(channel 153) and 2026-12-16 09:08 (channel 161). Whether that was during the
stall is not known. The access point reported its channel 81% busy at the first
time and 54% busy at about 09:20 on 12-16.

**Logging from 2026-12-16 09:22:** cron on the Pi runs `tools/wifi_log.sh`, which
writes a router ping each second and the link's channel and signal every 10 s to
`~/wifi-log/<date>.log`.

## Seen live: 2026-12-16 09:34, right after a base restart

**Wi-Fi and the EKF stalled together again**, with no explore run, no camera
and the robot standing still. Base was restarted at 09:34:47 while station was
up on the VM.

- **Before:** router pings were fine from 09:22 to 09:32 (slowest 196 ms), with
  one late reply at 09:33.
- **Stall:** from about 09:34:53 to 09:35:30, with replies up to 7.5 s late.
  `ekf_filter_node` logged eight delays of 0.8 to 4.1 s in the same period.
- **It cleared by itself**, with base and station still running.
- **Link during the stall:** -62 dBm, transmit rate 27 Mbit/s (263 just before).
- **Traffic afterwards:** about 100 KB/s out, so steady traffic is small. It was
  not measured during the stall.

**What changed at the restart:** base had been announcing itself only on
loopback since the 2026-12-15 boot (see `chores.md`, 2026-12-16). After the
restart it was talking to the VM over Wi-Fi. ROS discovery traffic at startup
may have set off the stall; this is one event, so not proven.

**Restarting base does not reproduce it** (2026-12-16, 09:39 to 09:46). Three
restarts with station up, each recorded for 90 s: no late pings and no EKF
delays, although each one sent the same kind of startup burst (peak about
3 MB/s, back to 100 KB/s within 15 to 20 s). The same three with station down
were skipped: with no stall to compare against, they would show nothing.

**The link's transmit rate collapsed during the 09:34 stall**, from 263 to
between 14 and 27 Mbit/s, while the signal stayed at -62 to -64 dBm. In the
three clean restarts it never went below 175. A slow link at a good signal
suggests interference or a busy channel, or the Pi's radio; it does not say
which.

**Next:** in the next stall, look for the same collapse in `~/wifi-log`, and
ping the router from the Mac at the same time to tell the Pi from the channel.

## Recurrence: 2026-12-17, on 2.4 GHz

**The Pi moved from the router's 5 GHz band to 2.4 GHz at 17:04.** Router pings that day,
from `~/wifi-log`, up to about 17:40:

| Band | Pings | Lost or slower than 0.5 s |
|---|---|---|
| 5 GHz | 9,247 | 1.3% |
| 2.4 GHz | 2,275 | 46% |

- **The EKF stalled in both bags recorded on 2.4 GHz:** 3 delays over 1 s in
  `thu03-20261217-1729` (83 s), and 28 in `thu04-20261217-1736` (168 s, robot still), up
  to about 7 s.
- **The signal was strong** (-42 dBm), so distance was not the cause.
- **Not proven:** the robot software ran for much of the 2.4 GHz time, and its traffic may
  add to the losses. The stalls of 2026-12-16 were not on 2.4 GHz: the router was on
  channel 161.

**Netplan's `band: 5GHz`, set since 2026-12-10, does not hold the Pi there.** After a forced
reconnect at 17:42 the Pi was offline until 17:44:56, tried the 2.4 GHz access point several
times, then joined 5 GHz (5805 MHz).

**Plan (user, 2026-12-17): a USB Wi-Fi dongle.** Suggested: Alfa AWUS036ACM (MT7612U), whose
driver and firmware are already on the Pi. Not bought. The built-in Wi-Fi's access point is
not pinned meanwhile.

**Next:** repeat the explore run with a bag on 5 GHz, and check in `~/wifi-log` that it stayed
there. If the EKF still stalls, the dongle will not cure it.
