# F23 — Clean package boundaries; retire dome_control

**Priority**: not set (the user's call)

**Date Created:** 2026-12-17

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Fix what a review of the whole stack (2026-12-17) found wrong
with the boundaries between the DOME packages. dome_mission becomes the one
handler of `/intent` and is actually started. dome_control is split up and
archived. The shared pieces get one definition each.

Filed here because it spans repos. **Approved for code
(2026-12-17): TF23.1 to TF23.3 only.**

The review read code, launch files and logs. Nothing was run on the robot.

## What is sound, and stays

- **One-way dependencies, mostly.** Packages share types through `*_msgs`
  packages. Two imports point the wrong way (finding 3).
- **One gate for motion.** `twist_mux` is the only publisher of `/cmd_vel`.
- **Pure logic apart from ROS.** About 60% of the source lines are in files with
  no ROS import. dome_viz and dome_nav's algorithms are the models to copy;
  `dome_nav/test/test_ros_free_modules.py` enforces it.
- **Tests.** About as many lines of test as of source (29,000 each).
- **Launch rules** are written down and tested.

## Findings

### Boundaries

1. **`/intent` often has no listener.** dome_voice publishes it in `explore`,
   `navigate` and `semantic` runs with voice on, but only `pad` and `dev` start a
   handler (dome_control). No dome2 file starts dome_mission. A spoken "stop"
   does nothing in those runs.
2. **Two handlers are written for `/intent`**, with two parsers. The payload is
   untyped JSON, built separately by dome_voice (two nodes), dome_pad and
   dome_control.
3. **Two imports point the wrong way.**
   - dome_voice imports `dome_control.announcement_contract`, so voice cannot run
     without dome_control, which in turn needs dome_semantic.
   - dome_vision_ros imports dome_semantic's class profiles, to label its
     overlay. *Accepted*: it is one small file with one owner.
4. **Cancelling goals on a stop lives in the web page's bridge, on the VM**
   (`go_to.py`, `survey.py`), and covers only goals that bridge sent. After a stop
   and a Release, a goal from rviz2 or `dm explore-start` can resume.
5. **dome_control holds five unrelated jobs**: intents, a CLI, process control,
   telemetry and the spin survey. `dm` and the map page have replaced most of it.

### Duplication and dead code

6. **The `~/.dome` path is worked out in at least six places, and three ignore
   `DOME_HOME`**: dome_nav's `explore_telemetry.py`, dome_semantic's
   `semantic_persistence.py` and dome_control's `csv_logger.py`. It has already
   leaked: `startup_soak.py` sets its own `DOME_HOME`, yet its
   `slam-*-soak_*.jsonl` files are in the robot's `~/.dome/telemetry`.
7. **dome_semantic's `geometry.py` is a copy of dome_vision's.** Only
   `Intrinsics` is used.
8. **The spin survey feeds nothing.** It gates `/oak/embeddings`, which has no
   subscriber and is off by default.
9. **dome_control's `/telemetry` topic has no subscriber**, and dome_telemetry's
   settled design already retires its CSV log.

### Testability

10. **Nothing tests the contracts between packages.** Each package passes its own
    tests while voice sends intents nobody handles (finding 1).
11. **Two node classes are too big to test well.** Both are out of scope here
    (*Follow-on*).
    - `ExplorerManagerNode`: 999 lines, 51 methods, about 50 attributes. Its
      session rules (stuck, timeout, blacklist, patience) sit among ROS calls.
    - `OakRoboflowNode`: 742 lines, with a 122-line loop.

### Consistency

12. **Docs disagree with the code.**
    - The onboarding guide predates four packages.
    - dome2's spec calls dome_viz read-only, though it drives the robot.
    - The launch conventions say three files wait on dome_nav I13, which is closed.
13. **Style rules are applied unevenly.**
    - `_private` names are banned, but about 107 lines in dome_vision and 29 in
      dome_telemetry define or use them.
    - dome_nav and dome_telemetry have no ruff config.
    - dome_pad's commit hook is off in the Pi's clone.
    - dome_nav tracks 93 scratchpad files.
14. **`dome2/package.xml` leaves out packages it uses**: `dome_nav_msgs`, which it
    imports, and five packages it launches.

## Target

| Layer | Packages | May import |
|---|---|---|
| Types | `*_msgs` | nothing from DOME |
| Shared helpers | `dome_common` (new) | nothing from DOME |
| Robot abilities | dome_vision, dome_semantic, dome_nav, dome_telemetry | the layers above; dome_vision may also read dome_semantic's class profiles |
| Decisions | dome_mission | types and helpers |
| People | dome_voice, dome_viz, dome_pad | types and helpers; dome_viz may also read the class profiles |
| Assembly | dome2 | types and helpers; launches everything |

**dome_mission** owns `/intent`, the multi-step behaviours, and cancelling goals
on a stop. It is not the only sender of goals: rviz2, the map page and `dm` still
send their own, and the last one wins.

## Where dome_control goes

| Part | Goes to |
|---|---|
| Intent handling | dome_mission (its F08, amended below) |
| Square, circle, rotation, timed moves | `dm pattern`, in dome2 |
| Announcement wrapper | deleted; `dome_voice_msgs/Announcement` is used directly |
| Telemetry node and CSV log | deleted; dome_telemetry's planned sampler covers it |
| Spin survey, scene stub | deleted |
| CLI, launch, process and map commands | deleted; `dm` replaces them |

The repo is archived on GitHub, not deleted.

### `dm pattern`

`dm pattern NAME=square SIZE=1`, on the robot with base up. **The robot moves.**

- **`line`, `spin`, `square` (`DIR=cw|ccw`) and `circle`.** Each ends by itself;
  `TURNS` or `LAPS` makes it a stress run.
- **It prints the motion commanded and the motion `/odom` reports**, for dome2/I01.
- **A master stop ends it for good.** Release does not resume it.
- **It refuses to start while Nav2 runs**, since it outranks Nav2 in `twist_mux`.
- **The circle is fixed.** Today `diameter` changes only how long it drives.

### Changes to dome_mission F08

- **`drive_square` is dropped from `/intent`**: nothing sends it, and `dm pattern`
  covers it. So is `count_objects`, a stub.
- **"Stop" cancels every Nav2 and explorer goal**, whoever sent it. So does a
  `/stop` from the page.
- **The robot's pose comes from TF**, as in dome_nav and dome_viz. This should
  also fix dome_mission/I02.

## Decisions

Answered by the user on 2026-12-17.

| # | Question | Answer |
|---|---|---|
| D1 | Any dome_control CLI commands to keep? | **None.** `dm` replaces the whole CLI. The Makefile holds no logic; it calls programs that do (below) |
| D2 | Does a spoken "stop" also latch the master stop? | **No.** It cancels goals only |
| D3 | Should a stop cancel goals that rviz2 or `dm explore-start` sent? | **Yes** |
| D4 | Should `/intent` have its own message type, in place of JSON text? | **Yes**, with F08, in a new `dome_mission_msgs` |
| D5 | Where does shared code such as `dome_home()` live (dome_nav/I41)? | **In a shared package**; there is none today. Proposed name: `dome_common` |
| D6 | Spoken "left" and "right" when Nav2 is not running? | **Refuse, and say so** |
| D7 | What does the pad's Status key say? | **Battery level and what the robot is doing** |

### `dome_common` (D5)

- **Plain Python: no ROS, and no import of another DOME package.**
- **Code goes in only when two packages already need it.** It starts with
  `dome_home()` and a safe file write.
- Message types stay in the `*_msgs` packages.

### No logic in the Makefile (D1)

A target names a launch file or a program, and passes its options on. Most already
do. These do not, and their logic moves into `dome2/dome2/`:

- `explore-start` and `sim-go`: the action goal written out in the Makefile.
- `clear-costmap`: the service call, its time limit and its error message.
- `maps`: the `ls`, `sed` and `grep` pipeline.
- `slam` and `nav2`: the saved-map checks and messages.

*Stays*: checking options and which computer this is, since that happens before any
target runs.

## Out of scope

- **Follow-on features, not filed yet:**
  - dome_nav: move the explorer's session rules into a pure class. Best after the
    I42 and I38 robot tests, which check the present code.
  - dome_vision: split the node. Its `f42-node-refactor.md` is already open.
- **Old dome_nav launch files and Nav2 configs**: F36 already plans their removal.
  Only `robot_explore.launch.py` is touched here, once dome_mission stops using it.
- **One repo for all packages**: see dome_mission's `repo-consolidation.md`.
- **Renaming launch files** (F19) and **voice in base** (F18). When F18 lands,
  dome_mission moves into base with voice.
- **Finding 13's style clean-up**: chores, per repo.

## How to Demo

**Setup**: base up on the robot, 2 m of clear floor, dome_control moved out of
`~/ros2_ws/src`, and its `build/` and `install/` directories removed.

**Steps**:
1. `dm pattern NAME=square SIZE=1`. Run it again and press STOP halfway, then
   Release.
2. `dm explore MAP=<name> VOICE=1`, then `dm explore-start`. Say "stop".
3. Start exploring again, press STOP on the page, wait 5 s, press Release.
4. `bl dome2 pad.launch.py`, then press the pad's Status key.
5. `ros2 topic info /intent`.

**Expected output**:

- Step 1 drives the square and prints both motions. The second run stays still
  after Release.
- In step 2 the survey ends.
- In step 3 the robot stays still after Release.
- In step 4 the robot speaks its status.
- Step 5 shows one subscriber, `mission_node`.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
