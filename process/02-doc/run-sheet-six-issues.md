# Run sheet: one robot session for six issues

**Issues:** dome_nav I16, I24, I31, I36; dome_vision I06, I09.

**About an hour.** The robot stands still until part 4. Keep the pad in hand
throughout: Nav2 is live in parts 1 and 2, though no goal is sent.

## Before

Build on the robot, and dome_viz on the VM as well once it has the changes.
Stop any slam, Nav2, explorer or vision launch first; leave base running.

```bash
# pi
cd ~/ros2_ws
colcon build --packages-select dome_nav dome_vision_ros
source install/setup.bash
```

## Part 1: the old start-up, robot still, about 10 min

**Done 2026-12-12: I31 was caught in cycle 3** (findings in the issue). Don't
repeat it.

Looks for I31's cause. It stops early after two hangs.

```bash
# pi
cd ~/ros2_ws/src/dome2
python3 tools/startup_soak.py nav --start include --count 10 --stop-after-hangs 2
```

## Part 2: the new start-up, robot still, about 20 min

Nav2 and slam each start as a process of their own.

The script stops by itself, and says why, when base's scans or position stop
arriving or a shared-memory lock is stuck. Then, with the robot still:

```bash
# pi
dm base-stop
pkill -9 -f ros2-daemon
rm -f /dev/shm/fastdds_* /dev/shm/sem.fastdds_*
dm base-restart
```

```bash
# pi
cd ~/ros2_ws/src/dome2
python3 tools/startup_soak.py nav --start process --count 30
```

**Pass:** every line ends `good=True`. `has_map_files` covers I16.

## Part 3: the camera, robot still, about 15 min

```bash
# pi
cd ~/ros2_ws/src/dome2
python3 tools/startup_soak.py camera --count 10
```

**Pass:** `bad_lines=0` and `leftovers=0` on all ten (I06).

Then start the camera by hand, with the clutter unit in a second terminal:

```bash
# pi, terminal 1
bl dome_vision_ros robot.launch.py
```

```bash
# pi, terminal 2
bl dome_nav robot.launch.py --unit floor_clutter
```

- RViz's Image display lists and shows `/oak/image/compressed` and
  `/oak/image_annotated/compressed` (I09).
- dome_viz's camera panel shows the picture.
- `/dome_nav/clutter_overlay/compressed` shows a picture.
- Stop both from the launch UI: no abort, no flood of errors (I06).

## Part 4: a short exploration, THE ROBOT MOVES, 10 to 15 min

Block one pocket first, so that a goal there fails.

```bash
# pi, terminal 1
bl dome2 explore.launch.py --map_name six1
```

```bash
# pi, terminal 2
ros2 action send_goal --feedback /explore_area dome_nav_msgs/action/ExploreArea "{map_name: ''}"
```

After it ends, or after 15 minutes, Ctrl-C terminal 1, then:

```bash
# pi
ls -l --full-time ~/.dome/slam_maps/six1.*
pgrep -af "slam_toolbox|nav2_container|explorer_manager"
```

- No goal lands within 0.5 m of an earlier failed one, unless the log says the
  blacklist was cleared in between (I24).
- `six1.pgm` is no older than `six1.posegraph` (I16).
- The `pgrep` prints nothing: everything stopped.

## What this run cannot settle

- **I36's lost reply,** about 1 start in 34.
- **I31's cause,** if part 1 never hangs. Part 2 can still prove the fallback.
