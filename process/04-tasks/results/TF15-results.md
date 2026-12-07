# TF15 results

## TF15.0 — prototype of `make backlog`'s output

Written by hand on 2026-12-06 from the real folders, for the rank file
`stack/backlog-rank.md` as first drafted. The ranked part is the rank file's table with a number added, printed as
markdown so that it renders in a session. In the unranked part, titles are
the files' own first headings, with the repeated ID removed. The priority column is the file's
`Priority`, blank where the file has none (most issues).

The last line under CHECK is invented, to show a ranked item that has
closed. Everything else is real.

**DOME backlog: 37 features and 25 issues open in 10 packages.** Rank file last changed 2026-12-06.

### Ranked

| # | Item | Kind | What it is | Why it matters | Now |
|---|---|---|---|---|---|
| 1 | dome_nav/I33 | fix | Slam added a scan only about every 0.9 m of travel. It is now set to 0.3 m; the change has not been tried on the robot. | The map stops updating after short moves, so exploration ends early. Every mapping feature after it (F47, the hierarchical map) needs a map that keeps up. | Robot run `f11c`; in the same run check dome_viz/F08's dots and measure the Pi's CPU |
| 2 | dome_mission/F07 | new | Go-to drives to a pose next to the target, facing it, instead of onto the target's own position. | Makes "go to the can" end somewhere useful. Small, testable now, no other package needed; the patrol (F04) reuses it. | Written, not approved |
| 3 | dome_voice/F14 | new | A second wake word ("hey robbie") sends speech to Whisper and Claude on the VM. Claude emits an `/intent` or answers in speech, including general questions. | The robot can be spoken to in ordinary sentences, not only the fixed grammar. The biggest visible change on the list. |  |
| 4 | dome_voice/F09 | new | "Go to <place>" by voice, with the place names taken from the map and added to Vosk's grammar at runtime. | Joins the semantic map to voice: the robot can be sent to things it has found, by name. |  |
| 5 | dome_nav/F47 | new | The explorer drives up to an opening it can't fit through, looks in, and records places too narrow to visit. | Rooms behind openings too narrow to enter are missing from the map; the goal is a map of rooms and doors. | Awaiting approval |
| 6 | dome_mission/F04 | new | On request the robot visits a set of known targets, looks at each, and reports which are still there and which are missing. | The first real multi-step behaviour: a patrol with a result at the end. | Live demo blocked by dome_mission/I02 (no `amcl` in the explore stack) |
| 7 | dome_voice/F07 | new | A stop phrase the robot always listens for, with no wake word first. | Safety: a spoken stop that works at any time. The other stops need the map page or the pad in hand. |  |
| 8 | dome_mission/F06 | new | Exploration with two options: how far to explore and when to stop, and whether to record semantic targets on the way. | Turns exploring from all-or-nothing into something that can be asked for: "map this room". | Draft; open questions to settle, and needs dome_nav's extent fields |
| 9 | dome_mission/F08 | fix | Move `behavior_manager`'s intents into dome_mission, so one node handles every `/intent`. | Two nodes act on `/intent` without coordination, and `stop` can't interrupt a motion in `behavior_manager`. | Fixes the uncoordinated `stop` |
| 10 | dome_vision/F69 | fix | Fix the power supply the Pi and the OAK-D share: converter, cable, or a separate rail. | The Pi's 5 V rail browns out at about 12 W and resets the robot. The current settings are margin, not a fix. |  |
| 11 | dome2/I02 | fix | The EKF stopped publishing for 10.65 s on one run and 1.5 to 3.4 s on another. | Localisation stalls for seconds at a time, cause unknown. It undermines every navigation and mapping result. | With the EKF "Failed to meet update rate" errors |
| 12 | dome_viz/F08 | finish | The map page draws the explorer's frontiers as yellow dots. | Shows where the explorer means to go next, which is how a stuck or odd exploration run gets understood. Nearly done. | Needs the run in 1, then its tests |
| 13 | dome_voice/F15 | finish | Piper stays loaded and speaks a sentence at a time, with recent sentences cached, so speech starts sooner. | The robot took about 2 s to start speaking. The code is finished and unmeasured; an hour on the robot closes it. | Coded; only TF15.2 is left, timing on the robot |
| 14 | dome_pad/F02 | finish | The pad drives the robot over Wi-Fi only; Bluetooth is switched off. | One of the steps left is the safety check: the robot must stop when the pad is switched off mid-drive. | Two demo steps left, then close |
| 15 | dome2/F15 | tooling | One hand-ranked list of the stack's open work, and `make backlog` to print it with everything else that is open. | Priorities are spread over ten `current.md` files and nothing ranks one package against another. | TF15.0 in progress |

### The rest

```
UNRANKED (47)

dome2
  F02  High    Full-Stack Smoke Test
  F06  Medium  Build out the DOME simulation on the remote computer
  F16  Medium  `dm`: the stack's make targets from any directory
  I01          Wheel/EKF odometry drifts a lot

dome_control
  F16  Medium  List Detected Objects

dome_mission
  I01          Explore session intermittently crashes explorer_manager_node
  I02          mission_node's /amcl_pose has no publisher in the explore/sim launch
  I03          intent_parser.py's validation could be simpler

dome_nav
  F05  Medium  Sensor-Only Integration Test with Rosbag
  F09  High    dome_control <-> dome_nav Integration
  F10  Medium  Autonomous Exploration for Map Building
  F15  Medium  Path Novelty Scoring for Frontier Selection
  F36  High    Launch units: dome_nav's nodes as separately placeable sub-launches
  F41  High    measure exploration; goal timeout as a ceiling
  F42  High    Nav2 composed in one process on the robot
  F43  High    `domelog` plug-in: report, filters, replay
  I13          Real-robot Nav2 params not migrated to Kilted
  I16          The .pgm/.yaml map export fails; only the posegraph is saved
  I17          A phantom obstacle under a stopped robot never clears
  I19  Low     Pi unreachable for minutes during robot + VM runs
  I22  Low     A goal is declared stuck 0.06 m from its target
  I24  Medium  Goals keep returning to the same hard frontier
  I25  Low     The failure dump tells the operator to resume through `/intent`
  I30          The map save at shutdown does not land when a launch stops
  I31  Medium  The `nav2` unit started on its own often leaves an empty container

dome_semantic
  F33  High    Semantic Exploration (dome_nav x dome_vision Integration)
  I01          Range noise makes duplicate targets along one line of sight

dome_telemetry
  F04  High    `domelog`: offline telemetry analyzer (stage 1)

dome_vision
  F63  Medium  (no title found)
  F64  Medium  (no title found)
  F66  Medium  (no title found)
  I01          Light orange cast on /oak/image_annotated
  I02          OAK-D USB power draw crashes the Pi (undervoltage reset)
  I04          Depth reads ~0.6 m long on a small can at ~2 m
  I05          Cans double-labelled as cups, and steady false cups
  I06          depthai floods the log with USB read errors on stop
  I07          Target names differ between views, and the scheme is too rigid

dome_voice
  F01  Medium  List Objects Voice Command
  F03  High    One command table, matching the `/intent` contract
  F05  High    Record turns and replay them offline
  F06  Medium  End commands with a voice-activity model
  F08  Low     Support a USB mic array (ReSpeaker XVF3800)
  F10  Medium  Continuous listening: wake word detected in the live stream
  F11  Medium  Compare speech-to-text backends on recorded turns
  I01          Five test-suite regressions found during 2026-08-05 checkpoint
  I02          The voice runtime was not installed on the robot
  I03          The LLM gives up on repeated reply intents (get_status)

CHECK
  no title found: dome_vision/F63, dome_vision/F64, dome_vision/F66
  ranked but not open: dome_nav/F46 (in done/)
```

### Since the prototype

`make backlog`'s real output differs from the sample above in three small
ways: the first line reads "37 features, 25 issues in 10 packages"; the
`UNRANKED` line also counts the `[new]` items; and dome_vision's three
titles are found, so that `CHECK` line is gone. Run it to see the current
form.

### Found while gathering the data

- **dome_control's F19 is in its `done/` folder** (`Done: yes`), but
  dome2's `current.md` still lists "Land dome_control's F19" and has F02
  parked for it. The first draft of the rank file had a `DECIDE` line about
  it; that became dome2/F02's line. No `DECIDE` or `RUN` line is left in
  the draft, so that form is not shown in the sample.
- **dome_vision's F63, F64 and F66** don't start with an `# FNN — title`
  heading, so the scan found no title.
- The four `*_msgs` packages have no `process/` folder; they are left out
  silently.

## TF15.8 — Demo

### On the Pi (2026-12-07)

All four steps passed.

- **Step 1:** `make backlog` printed "38 features, 25 issues in 10
  packages". A count of the `F*` files in each package's `notdone/` and the
  `I*` files in each `open/` gives the same: 38 and 25, in 10 packages.
- **Step 2:** the `dome_pad/F02` block was moved from last to second in
  `stack/backlog-rank.md`. It printed as #2, with the rest one lower.
- **Step 3:** a `### dome2/F14` block was added (F14 is in `done/`). It
  printed as #16, with `CHECK: ranked but not open: dome2/F14 (in done/)`.
- **Step 4:** `/start` in a dome_nav session showed the 15-row ranked table
  (the user's check). The backlog command run from dome_nav's folder prints
  a table identical to dome2's.

The rank file was restored with `git checkout` after steps 2 and 3.

**Found:** a block in the wrong format (bold labels) stops `make backlog`
with `RankFileError: '### dome2/F14': no '- Kind:' line`. The message is
right, but it comes as a Python traceback.

### On the VM

**Not run.** The user accepted the VM on the Pi's result (2026-12-07): the
command only reads files, and the VM has the same checkouts after
`make pull`.
