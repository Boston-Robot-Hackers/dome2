# DOME backlog: the ranking

**The order of the items is the priority**, across every DOME package: the
first item is first. Edit it by hand; to re-rank, move an item's whole
block. `make backlog` prints the items as a numbered table, then every
other open feature and issue (dome2 F15).

Each item is a `###` heading and four lines, with a blank line before the
next item:

- **Heading**: `<package>/<F or I number>`. For work with no feature or
  issue file, write `DECIDE` or `RUN` and a few words.
- **Kind**: `new` (something the robot can't do today), `finish` (built,
  needs its last steps), `fix`, or `tooling`.
- **What**: the item in plain words.
- **Why**: why it matters. This is the reason for its place in the list;
  change it when the reason changes.
- **Now**: where it stands, or what it waits on. May be left empty.

An item not listed here is unranked. Delete a block when its item closes.

## Ranked

### dome2/I02

- Kind: fix
- What: The robot loses its own position for up to 32 s at a time (the EKF stalls), while the Pi's Wi-Fi is stalled.
- Why: First (user, 2026-12-16). A stall spoils any robot test, including I42's: on 2026-12-16 it ruined the `i42` run and left the Pi unreachable for over 5 minutes.
- Now: Wi-Fi is the likely cause, not proven. Wi-Fi is logged around the clock in `~/wifi-log`; next, compare with the Mac's pings in the next outage.

### dome_nav/I42

- Kind: fix
- What: Nav2 gets the robot's position late, then shuts itself down in the middle of a run.
- Why: Second, after dome2/I02 (user, 2026-12-16). While Nav2 can stop mid-run, every other robot test is unreliable, including I38's and the second-floor run (F53).
- Now: Smaller, fewer depth clouds built 2026-12-15; cause not proven. Needs the test run in dome_nav's `current.md`.

### dome_nav/I38

- Kind: fix
- What: The explorer keeps a goal it can no longer reach (a door shut behind it), then ends "done" with frontiers left and says nothing about them.
- Why: High (user, 2026-12-13). A run that stops early with a wrong "done" spoils every exploration result, including the second-floor run (F53).
- Now: Built 2026-12-15; needs the door test in dome_nav's `current.md`.

### dome2/I03

- Kind: fix
- What: `dm explore` starts a second stack while one is already running: two slam, Nav2 and explorers on the same topics.
- Why: Ranked by the user (2026-12-15). It spoiled run `low4`, and nothing warns when it happens.
- Now: Not started; proposed fix is to refuse to launch while a stack is up.

### dome_nav/F36

- Kind: new
- What: Drive on a saved map: a `localization` unit (`map_server`, `amcl`) and nav mode, its step TF36.3.
- Why: Placed here by the user (2026-12-12). One of the four things the user runs the robot for, and the only one `dm` can't do. It also unblocks dome_mission/F04, next below.
- Now: TF36.3 approved, not started. It can be built offline, then needs the robot

### dome2/F21

- Kind: finish
- What: `dm nav2` and `dm slam`: drive to goals set in rviz2, on a saved map or while mapping, with the camera on.
- Why: Proposed by Claude (2026-12-15). Built and driven on the robot; finishing it closes the user's everyday way to drive to a goal.
- Now: Left: TF21.0 (help screen), TF21.7 (camera load with Nav2), TF21.8 (tests, spec, README)

### dome_nav/F55

- Kind: new
- What: `slam_manager` saves the map about once a minute while it changes, so a crash loses at most a minute of mapping.
- Why: Proposed by Claude (2026-12-15). Every mapping run, including the second-floor run (F53) next, risks losing its map today. Small.
- Now: Not started; TF55.0 measures a save

### dome_nav/F53

- Kind: new
- What: One explore run on the second floor, a place the robot has never mapped.
- Why: Approved 2026-12-09. The real test of exploration in a new place with many rooms; it goes better after F37, F54 and I38.
- Now: TF53.0, preflight and discovery done. Next: block the stairs (TF53.1), the reach check, then the run.

### dome_nav/I40

- Kind: fix
- What: The robot stands still about 0.65 m from a goal beside the glass table until the explorer gives up.
- Why: About 20 s lost in each of `low6` and `low7`: a pattern, but it does not end runs.
- Now: Cause not found.

### dome_nav/F41

- Kind: finish
- What: Exploration runs are measured, and the goal timeout is a ceiling rather than a fixed 25 s.
- Why: Proposed by Claude (2026-12-15). Gives the numbers that say whether an exploration change helped; two steps left.
- Now: Left: TF41.8 (check the scorer hypothesis) and TF41.9 (live verify)

### dome_nav/I37

- Kind: fix
- What: Nav2's container segfaults or must be killed at every stop: 46 of 46 stops on 2026-12-12.
- Why: Proposed by Claude (2026-12-15). Not dangerous, but every stop ends in a crash, which hides real crashes and may leave stale processes.
- Now: Cause not looked into

### dome2/I01

- Kind: fix
- What: Wheel/EKF odometry drifts a lot: `map → odom` reached about 1 m in a few minutes of driving.
- Why: Proposed by Claude (2026-12-15). SLAM corrects it now, but it makes saved-map driving (F36) and long runs less reliable.
- Now: Next: a calibration drive. It does not wait on I02, but a stall during the drive would spoil it

### dome_mission/I02

- Kind: fix
- What: `mission_node` takes its pose from `/amcl_pose`, which nothing publishes in the explore stack.
- Why: Proposed by Claude (2026-12-15). Blocks dome_mission/F04's live demo; likely solved once F36 brings `amcl`.
- Now: The pose now comes from TF (2026-12-17); check on the robot, then close

### dome_mission/F04

- Kind: new
- What: On request the robot visits a set of known targets, looks at each, and reports which are still there and which are missing.
- Why: The first real multi-step behaviour: a patrol with a result at the end.
- Now: Live demo blocked by dome_mission/I02 (no `amcl` in the explore stack)

### dome_mission/F07

- Kind: new
- What: Go-to drives to a pose next to the target, facing it, instead of onto the target's own position.
- Why: Makes "go to the can" end somewhere useful. Small, testable now, no other package needed; the patrol (F04) reuses it.
- Now: Written, not approved

### dome_mission/F06

- Kind: new
- What: Exploration with two options: how far to explore and when to stop, and whether to record semantic targets on the way.
- Why: Turns exploring from all-or-nothing into something that can be asked for: "map this room".
- Now: Draft; open questions to settle, and needs dome_nav's extent fields

### dome2/F23

- Kind: finish
- What: Clean package boundaries: one handler of `/intent` (dome_mission), dome_control split up and archived, shared pieces defined once.
- Why: Placed by Claude next to dome_mission/F08, which is one of its steps (2026-12-17); the user has not ranked it. It is the work in hand.
- Now: Built up to TF23.5; TF23.6 (a `/stop` cancels goals on the robot) needs a go

### dome_mission/F08

- Kind: fix
- What: Move `behavior_manager`'s intents into dome_mission, so one node handles every `/intent`.
- Why: Two nodes act on `/intent` without coordination, and `stop` can't interrupt a motion in `behavior_manager`.
- Now: Built 2026-12-17 as dome2's TF23.4; tests (TF08.6) and the robot demo left

### dome2/F02

- Kind: tooling
- What: A staged bring-up of the whole robot stack that checks each layer before starting the next.
- Why: Proposed by Claude (2026-12-15). Saves guessing which layer broke. Parked until one node handles `/intent` (dome_mission/F08, just above).
- Now: TF02.0 and TF02.1 could start; TF02.2 and TF02.3 wait

### dome_nav/F51

- Kind: new
- What: The rest of the hierarchical map: obstacles, which floor the camera checked, doors not entered, and how complete a survey is.
- Why: Proposed by Claude (2026-12-15). The next step toward a full survey of a house; large, and needs robot recordings first.
- Now: TF51.1 (record depth by hand) needs the robot

### dome_semantic/F33

- Kind: new
- What: Explore with no map while dome_vision recognises objects, and place each on a semantic map.
- Why: Proposed by Claude (2026-12-15). The original goal that joins exploration and vision; much of it already works in parts.
- Now: Check what is left against today's stack

### dome_semantic/I01

- Kind: fix
- What: Range noise makes several targets for one object along the line of sight (five cans for two).
- Why: Proposed by Claude (2026-12-15). Spoils the semantic map F33 makes; fix alongside it.
- Now: 

### dome_vision/F69

- Kind: fix
- What: Fix the power supply the Pi and the OAK-D share: converter, cable, or a separate rail.
- Why: The Pi's 5 V rail browns out at about 12 W and resets the robot. The current settings are margin, not a fix.
- Now:

### dome_nav/F42

- Kind: finish
- What: Run Nav2's servers as components in one process instead of 11.
- Why: Proposed by Claude (2026-12-15). Less CPU and memory on the Pi, which matters more now that `LOW` keeps the camera on in every exploration.
- Now: Left: TF42.4 (live check) and TF42.5 (measure)

### dome_pad/F02

- Kind: finish
- What: The pad drives the robot over Wi-Fi only; Bluetooth is switched off.
- Why: One of the steps left is the safety check: the robot must stop when the pad is switched off mid-drive.
- Now: Two demo steps left, then close

### dome_viz/F10

- Kind: finish
- What: A dropdown on the camera panel chooses which picture it shows.
- Why: Proposed by Claude (2026-12-15). Small and built.
- Now: Left: TF10.5, check with the robot

### dome_viz/F09

- Kind: finish
- What: A light on the map page shows whether the ESP32 motor controller (`gendrv`) is up.
- Why: Proposed by Claude (2026-12-15). Small and built.
- Now: Left: TF09.6, live check with the robot

### dome_viz/F15

- Kind: finish
- What: The Drive panel's Stop is the master stop: it latches until Release.
- Why: Proposed by Claude (2026-12-16). Small and built; placed with the other dome_viz robot checks.
- Now: Left: TF15.3, check with the robot

### dome_viz/F17

- Kind: finish
- What: A Go to button: click the map, and Nav2 drives the robot there; a stop cancels the goal.
- Why: Proposed by Claude (2026-12-16). Built and tried in the simulator; the robot drives with nobody holding a control, so the robot check matters.
- Now: Left: TF17.7, check with the robot

### dome_viz/F16

- Kind: finish
- What: The camera panel also offers the OAK-D's depth, as a colour picture.
- Why: Proposed by Claude (2026-12-16). Built; the full-size depth may load the Wi-Fi, which the robot check measures.
- Now: Left: TF16.3, measure the cost and check with the robot

### dome_viz/F18

- Kind: finish
- What: Walls drawn as a yellow marker over ink wall points; frontiers turn blue.
- Why: Proposed by Claude (2026-12-16). Built; needs no robot, only a replay.
- Now: Left: TF18.5, check on a `viz01` replay

### dome2/F17

- Kind: new
- What: A camera in the VM's simulation, on the same topics as the real one, shown on the map page.
- Why: Proposed by Claude (2026-12-15). Lets camera features be tried without the robot. Approved 2026-12-10.
- Now: TF17.0 next

### dome2/F20

- Kind: finish
- What: `dm` is the front door: every normal run starts with `dm <target>`.
- Why: Proposed by Claude (2026-12-15). Built and used daily; only the demo is left.
- Now: Left: TF20.8, demo on the robot and the VM

### dome2/F16

- Kind: finish
- What: `dm` runs dome2's Makefile from any directory.
- Why: Proposed by Claude (2026-12-15). Built and used daily; only the demo is left.
- Now: Left: TF16.6, demo on the Pi and the VM

### dome2/F19

- Kind: tooling
- What: Launch files named for what they start, no `--unit`, fewer make targets.
- Why: Proposed by Claude (2026-12-15). Makes the stack easier to follow; housekeeping, so below the features.
- Now: Decisions settled (TF19.0); not approved to start. Next: TF19.1

### dome2/F18

- Kind: tooling
- What: Voice starts from `base.launch.py` at boot, and nowhere else.
- Why: Proposed by Claude (2026-12-15). Comes after F19.
- Now: Not started

### dome_telemetry/F04

- Kind: tooling
- What: `domelog`: one tool that reads a run's telemetry, ROS logs and `sar` files and says what happened when.
- Why: Proposed by Claude (2026-12-15). Would have made I02's log survey quick; I02 is open again (2026-12-16).
- Now: TF04.0, settle the output prototypes

### dome_nav/F52

- Kind: new
- What: While exploring, drive faster toward far goals and stay gentle on near ones: the explorer sets Nav2's speed limit per goal from its distance.
- Why: Asked for after the `house` sim run, where 7 of 28 goals were 8 to 14 m away at the tight-space speed. Ranked low by the user.
- Now: Written 2026-12-10; three decisions open (TF52.0), not approved

### dome_viz/F14

- Kind: new
- What: A symbol on the map wherever the camera found a low object, kept for the run.
- Why: Proposed by Claude (2026-12-15). Nice to see, not needed to drive.
- Now: TF14.0, settle the symbol with the user

### dome_viz/F13

- Kind: new
- What: Paint the low obstacles the depth camera marked over the camera picture.
- Why: Proposed by Claude (2026-12-15). Helps judge false marks; F12 covers most of the need.
- Now: TF13.0, settle the picture with the user

### dome_viz/F11

- Kind: finish
- What: Wall lines on the map follow each wall's own angle.
- Why: Proposed by Claude (2026-12-15). Only an optional step is left; could be closed.
- Now: Left: TF11.5, optional

### dome_nav/F56

- Kind: new
- What: `collision_monitor` also stops for the low things the depth camera marked.
- Why: Proposed by Claude (2026-12-15). Low priority by the user (2026-12-14).
- Now: Not started

### dome_nav/F50

- Kind: new
- What: An exploration run does not end "no goals left" on a map that is out of date.
- Why: Proposed by Claude (2026-12-15). Low priority by its own file; could be closed by tuning instead of code.
- Now: TF50.1 needs the user

### dome_nav/F15

- Kind: finish
- What: Score frontiers by how much unknown space lies along the path to them.
- Why: Proposed by Claude (2026-12-15). Code done since July; only a live check is left.
- Now: Left: T05, live verification

### dome_nav/I39

- Kind: fix
- What: The robot grazed a post while turning on the spot to a goal heading nobody needs.
- Why: Proposed by Claude (2026-12-15). The fix (`yaw_goal_tolerance` 3.15, explore only) held in `low7`; probably closable.
- Now: Propose closing

### dome_mission/I01

- Kind: fix
- What: `explorer_manager_node` crashed at the end of a sim exploration.
- Why: Proposed by Claude (2026-12-15). Seen in the sim only; may be stale after dome_nav's changes.
- Now: Check whether it still happens

### dome_vision/F64

- Kind: new
- What: Use each detection's depth in the tracker, so two same-class objects at different distances stop sharing a track.
- Why: Proposed by Claude (2026-12-15). Improves the semantic map's counts; not urgent.
- Now: Not started

### dome_vision/F63

- Kind: new
- What: Use the OAK-D's gyroscope so a camera pan stops breaking tracks.
- Why: Proposed by Claude (2026-12-15). Same reason as F64.
- Now: Not started

### dome_vision/F66

- Kind: tooling
- What: All dome_vision defaults move into a shipped `defaults.yaml`; the runtime file holds only overrides.
- Why: Proposed by Claude (2026-12-15). Housekeeping.
- Now: Not started

### dome_mission/I03

- Kind: tooling
- What: `intent_parser.py`'s validation could be simpler.
- Why: Proposed by Claude (2026-12-15). A design question, not a bug.
- Now: 

### dome_voice/F14

- Kind: new
- What: A second wake word ("hey robbie") sends speech to Whisper and Claude on the VM. Claude emits an `/intent` or answers in speech, including general questions.
- Why: The robot can be spoken to in ordinary sentences, not only the fixed grammar. The biggest visible change on the list. Moved to the bottom by the user (2026-12-10).
- Now:

### dome_voice/F09

- Kind: new
- What: "Go to <place>" by voice, with the place names taken from the map and added to Vosk's grammar at runtime.
- Why: Joins the semantic map to voice: the robot can be sent to things it has found, by name. Moved to the bottom by the user (2026-12-10).
- Now:

### dome_voice/F07

- Kind: new
- What: A stop phrase the robot always listens for, with no wake word first.
- Why: Safety: a spoken stop that works at any time. The other stops need the map page or the pad in hand. Moved to the bottom by the user (2026-12-10).
- Now:

### dome_voice/F15

- Kind: finish
- What: Piper stays loaded and speaks a sentence at a time, with recent sentences cached, so speech starts sooner.
- Why: The robot took about 2 s to start speaking. The code is finished and unmeasured; an hour on the robot closes it. Moved to the bottom by the user (2026-12-10).
- Now: Coded; only TF15.2 is left, timing on the robot

### dome_voice/I02

- Kind: fix
- What: The voice runtime was not installed on the robot.
- Why: Proposed by Claude (2026-12-15). Kept with the voice items, which the user moved to the bottom.
- Now: Installed; waits on the full-pipeline robot test

### dome_voice/F03

- Kind: fix
- What: One voice command table, every intent one that some package handles ("explore" does nothing today).
- Why: Proposed by Claude (2026-12-15). Kept with the voice items, which the user moved to the bottom.
- Now: 

### dome_voice/F05

- Kind: tooling
- What: Record voice turns and replay them offline, to measure each change.
- Why: Proposed by Claude (2026-12-15). F06, F07, F08 and F11 all need its numbers.
- Now: 

### dome_voice/F11

- Kind: new
- What: Compare speech-to-text backends on the robot's own recorded audio.
- Why: Proposed by Claude (2026-12-15). Vosk's small model is the weakest part; needs F05.
- Now: 

### dome_voice/F06

- Kind: new
- What: Silero VAD decides when a command ends, in place of the loudness rules.
- Why: Proposed by Claude (2026-12-15). Motor noise reads as speech today; needs F05 to measure.
- Now: 

### dome_voice/F10

- Kind: new
- What: Continuous listening: the wake word is caught in the live stream, with no mode switching.
- Why: Proposed by Claude (2026-12-15). Fixes missed wake words after a turn.
- Now: 

### dome_voice/I01

- Kind: fix
- What: Five dome_voice tests fail (found 2026-08-05).
- Why: Proposed by Claude (2026-12-15). Old; check whether they still fail.
- Now: 

### dome_voice/F08

- Kind: new
- What: Support a USB mic array (ReSpeaker XVF3800).
- Why: Proposed by Claude (2026-12-15). Low until the hardware is bought.
- Now: 

### dome_control/F16

- Kind: new
- What: An intent and CLI command that list the objects the camera detects now.
- Why: Proposed by Claude (2026-12-15). Small; dome_voice/F01 adds the voice word for it.
- Now: 

### dome_voice/F01

- Kind: new
- What: The voice word "objects" for dome_control/F16's `list_objects`.
- Why: Proposed by Claude (2026-12-15). Comes with dome_control/F16.
- Now: 
