# DOME backlog: the ranking

**This is the user's priority list of future features**, across every DOME
package: at most ten, the first item first. Edit it by hand; to re-rank,
move an item's whole block. `make backlog` prints the items as a numbered
table, then every other open feature (dome2 F15, F25).

**No issues here.** Issues are technical debt. Each package tracks its own
in its `process/02-doc/current.md`.

Each item is a `###` heading and four lines, with a blank line before the
next item:

- **Heading**: `<package>/<F number>`.
- **Kind**: `new` (something the robot can't do today), `finish` (built,
  needs its last steps), or `tooling`.
- **What**: the item in plain words.
- **Why**: why it matters. This is the reason for its place in the list;
  change it when the reason changes.
- **Now**: where it stands, or what it waits on. May be left empty.

A feature not listed here is unranked. Delete a block when its feature
closes; to add an eleventh, take one out.

## Ranked

### dome_semantic/F39

- Kind: new
- What: Label-free object discovery on the robot: the merged design's geometric chain (depth proposer, distance gate, promotion, seeing-through removal, wall test) run live as the robot drives; then the Mac model server (H0), appearance proposals (H3) and naming (H5).
- Why: Placed first by the user (2026-12-20). Follows F38, which answered yes for geometry on three recordings.
- Now: Runs live with names. TF39.12 (measuring accuracy) in hand: two rooms scored; next the hard cases in the second room, then a live run with the post rule and two-view naming.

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

### dome_nav/F41

- Kind: finish
- What: Exploration runs are measured, and the goal timeout is a ceiling rather than a fixed 25 s.
- Why: Proposed by Claude (2026-12-15). Gives the numbers that say whether an exploration change helped; two steps left.
- Now: Left: TF41.8 (check the scorer hypothesis) and TF41.9 (live verify)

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

### dome_semantic/F43

- Kind: new
- What: Object or not: a small classifier on the robot scores each candidate from one masked image, before association. It filters out candidates that are not objects, and chooses the two views sent for naming.
- Why: Placed tenth by the user (2026-12-29). On two replayed recordings it took false objects from 24 to 2.
- Now: Checks done to TF43.4; the user chose the strict filter with the view chooser (2026-12-29). Two replay checks in hand, then TF43.5.
