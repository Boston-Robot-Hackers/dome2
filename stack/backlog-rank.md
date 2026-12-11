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

### dome_nav/F37

- Kind: new
- What: The local costmap marks obstacles below the lidar plane (a can, a shoe) from the OAK-D's depth, so the robot plans around them.
- Why: Put first by the user (2026-12-10): the lidar sees nothing below its plane, so the robot drives into low things.
- Now: Stray-mark filter built, not yet checked in the costmap. TF37.3 to TF37.5 left

### dome_nav/F54

- Kind: new
- What: The local costmap marks flat floor clutter (a sock, a cable) from the colour image, so the robot steers around it.
- Why: Depth and lidar can't see flat things. Approved by the user ahead of finishing F37 (2026-12-11).
- Now: Built, checked with made-up images; the first drive with the real camera is next

### dome_nav/I33

- Kind: fix
- What: Slam added a scan only about every 0.9 m of travel. It is now set to 0.3 m, and the map kept up in the runs since. Left to do: a run must not end "no goals left" on a map that has not changed since the last move.
- Why: An exploration run can still end early on a stale map. Every mapping feature after it (the hierarchical map) needs a run that ends on a current map.
- Now: Config checked on the robot (2026-12-07); Pi CPU about 30% busy (2026-12-08). The ending rule is filed as dome_nav/F50, deferred at low priority (2026-12-08)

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

### dome_mission/F08

- Kind: fix
- What: Move `behavior_manager`'s intents into dome_mission, so one node handles every `/intent`.
- Why: Two nodes act on `/intent` without coordination, and `stop` can't interrupt a motion in `behavior_manager`.
- Now: Fixes the uncoordinated `stop`

### dome_vision/F69

- Kind: fix
- What: Fix the power supply the Pi and the OAK-D share: converter, cable, or a separate rail.
- Why: The Pi's 5 V rail browns out at about 12 W and resets the robot. The current settings are margin, not a fix.
- Now:

### dome2/I02

- Kind: fix
- What: The EKF stopped publishing for 10.65 s on one run and 1.5 to 3.4 s on another.
- Why: Localisation stalls for seconds at a time, cause unknown. It undermines every navigation and mapping result.
- Now: With the EKF "Failed to meet update rate" errors

### dome_viz/F08

- Kind: finish
- What: The map page draws the explorer's frontiers as yellow dots.
- Why: Shows where the explorer means to go next, which is how a stuck or odd exploration run gets understood. Nearly done.
- Now: Dots seen on the map page in the robot runs of 2026-12-08; its tests are left

### dome_pad/F02

- Kind: finish
- What: The pad drives the robot over Wi-Fi only; Bluetooth is switched off.
- Why: One of the steps left is the safety check: the robot must stop when the pad is switched off mid-drive.
- Now: Two demo steps left, then close

### dome_nav/F52

- Kind: new
- What: While exploring, drive faster toward far goals and stay gentle on near ones: the explorer sets Nav2's speed limit per goal from its distance.
- Why: Asked for after the `house` sim run, where 7 of 28 goals were 8 to 14 m away at the tight-space speed. Ranked low by the user.
- Now: Written 2026-12-10; three decisions open (TF52.0), not approved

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
