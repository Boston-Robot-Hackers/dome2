# Design: open-ended object discovery

**Version:** 3

**Last edited:** 2026-12-08

Status: **agreed direction; nothing built, nothing filed as a feature.**
Prototypes come first, outside the DOME repos. No DOME code changes until
they pass.

Sources:

- `dome_architecture_review.md` (repo root, 2026-11-13): why
  `dome_semantic` has to change, and the path it proposes.
- *Open-Ended Object Discovery for a Mobile Robot* (draft, November 2026):
  the generic proposal, "the Drive proposal" in the review. **This note
  replaces it.** Its build order and platform assumptions are dropped;
  what is still useful is in section 8. The original is in the owner's
  Google Drive; a markdown copy was in `dome_nav` until 2026-12-08 (git
  history, commit `b5c2818`).
- `dome_nav/process/02-doc/design-survey.md`: the hierarchical map, which
  shares a detector and a recording session with this work.

Claims marked **[unverified]** were not checked against code, hardware or a
measurement.

## 1. Goal

The robot builds a lasting catalogue of the objects it finds on the floor,
with no fixed list of classes. Each object has a position that stays
correct when the map is corrected, the evidence it was seen from, and an
embedding that answers a text query ("something like a backpack").

**This fully replaces the way `dome_vision` identifies cans and cups.**
"Can" and "cup" stop being detector classes and become saved text queries.

## 2. What is replaced

A fixed class label carries the present design in four places (review,
finding 2). All four change, so this is a new chain, not a new model.

| Place | Today | After |
|---|---|---|
| Detector | A two-class Roboflow model on the camera | Class-free proposers |
| Association | Sightings match only on the same label | Geometry, then appearance |
| Message | `SemanticTarget.label`, one string | Labels as scored attributes, assigned late |
| Mission | Go-to-target looks the label up exactly | A text query against the catalogue |

It also removes the robot's dependence on a Roboflow account:
`dome_vision_ros/config/roboflow_oak.yaml` requires `ROBOFLOW_API_KEY`
today.

## 3. The pipeline

| Stage | Runs on | What it does |
|---|---|---|
| Sense | Camera | Depth and RGB |
| Propose, geometric | Pi, on selected frames | Depth points above the floor, in a size band, clustered; gives position and extent |
| Propose, learned (later) | Camera | A one-class "objectness" detector with 3D position and tracking |
| Record | Pi | Each sighting kept as evidence: the robot pose it was seen from, position relative to that pose, crop, depth patch, time |
| Associate and promote | Pi | Same object when geometry agrees, plus appearance once an embedding exists; promoted after sightings from two or more viewpoints |
| Describe | VM | Mask, image embedding, optional caption, for the best crops of each object; asynchronous |
| Store | Pi | SQLite: observations and objects |
| Query | Either | Text to embedding to ranked objects |

Three points in it are deliberate:

- **Sightings are stored relative to the pose they were seen from,** never
  as a running average in the `map` frame. The average is what failed in
  `dome_semantic` (review, finding 1), and the proposal repeats it.
- **The geometric proposer is one module with three users:** the local
  costmap (`dome_nav` F37), the depth obstacle layer (`dome_nav` F51) and
  object candidates here. Navigation keeps to the geometric one; a costmap
  should not depend on a learned model.
- **The robot works without the VM.** Describing is the only stage that
  needs it, and nothing waits for it.

## 4. Decisions (owner, 2026-12-08)

- **Scope:** floor objects only in the first version. The lens is 0.145 m
  above the floor and cannot see a tabletop.
- **Cutover:** the can/cup detector stays until the new path matches it on
  a recording (section 6, step 4).
- **No Roboflow:** no account, no server connection, no fee. Open models,
  run locally. The only outside contact is the one-time download of model
  weights.
- **Offboard machine:** the Linux VM on the Mac, not native macOS. So the
  models run on the VM's CPU; the Mac's GPU is not reachable from a VM
  **[unverified on this VM]**.
- **Prototypes first:** a new scratch repo on the VM, plain Python, working
  offline on recordings.
- **Shared proposer:** as in section 3.
- **Recording:** one session serves this work and `dome_nav` TF51.1. **RGB
  may be recorded** for it; the map builder itself needs depth only.
- **Fallback discovery is dropped** from the first version: a segmenter
  over full frames is too slow on a CPU to run routinely.
- **Power is a gate** (section 7).

## 5. Deferred, not dropped: a learned proposer on the camera

The owner wants the camera's own compute used. The plan:

1. Open models on the VM label the robot's own recordings: every object,
   no class names.
2. A small one-class detector is trained on those labels.
3. It replaces the can/cup model in the camera's network slot, with
   on-camera tracking and cropping.

It covers what geometry misses: things with little height, such as a sock
or a sheet of paper.

**It is added after the geometric path works end to end.** Its gate is
recall against the geometric proposer, frame rate on the camera with depth
running, and power draw.

Risks, all **[unverified]**: the camera's chip is old, so a model small
enough to run at a useful rate may miss small objects; the conversion tool
may be an online service; a model trained on one room will be weak.

## 6. Proofs of concept

All offline, on one recording. Each has a question that can fail.

1. **The recording.** Teleoperate through a room with cans, cups and
   unlabelled things (a shoe, a sock, a box, a pen, a cable) at measured
   positions, closing a loop. Record RGB, depth, scan, TF and the saved
   posegraph, with the power log running.
   *Question:* is the data complete, and did the 5 V rail hold?
   The checklist for this session is section 11.
2. **Geometric proposer.** *Question:* how many of the placed objects does
   it find between 0.5 and 2 m, and how many false candidates per frame?
   Known hazards (`dome_vision` F72): pale tape reads 3 to 5 cm high;
   printed patterns are poorly seen.
3. **Model timing on the VM.** A small segmenter and a small embedding
   model, loaded directly from their open releases.
   *Question:* seconds per crop, crops per minute with the explorer
   running beside it, and does it all run with the network unplugged?
4. **Late labelling against the old detector.** *Question:* on the same
   frames, do "a soda can" and "a cup" rank the right crops first, as well
   as the Roboflow model finds them? This is the cutover test.
5. **Anchoring.** Project the sightings once through recorded TF and once
   through the final posegraph. *Question:* does one can become one
   cluster after the loop? This re-runs the failed TF33.0 case offline.
6. **Association and promotion.** *Question:* does the object count on the
   whole recording match the ground-truth sheet?

Only after step 6 does anything go into DOME.

If step 3 or 4 fails with small models on a CPU, the fallback is a small
native process on the Mac for the embedding only. Not built unless a
measurement forces it.

## 7. Power

The Pi and the camera's hub shared one 5 V rail, and the Pi browned out
below about 4.8 V (`power_testing.md`; `dome_vision` F69).

**The owner believes the rail is already fixed, and this design assumes
so.** F69 was still open on paper on 2026-12-08; the first recording
session's power log is what confirms it.

- **Every proof of concept and every later gate reports power:** watts,
  5 V typical and minimum, the `throttled` flag, undervoltage events. On
  battery, charger unplugged, pack voltage noted.
- **A setting that brings undervoltage events fails,** whatever its
  accuracy.
- **Keep new load off the Pi.** The proposer runs on selected frames, not
  every frame; the heavy stages run on the VM.
- **Data survives a hard reset.** Recordings are written in short chunks;
  the object store is safe against power loss mid-write.
- **The first version probably draws less at the camera,** since it
  removes the can/cup network and adds nothing there **[unverified]**.

## 8. Starting values and data model (from the proposal, untested)

Taken from the proposal as a first guess. None of it has been tried;
proofs of concept 2, 5 and 6 are where these get corrected.

### What counts as an object

Four cues. The first proposes candidates; the other three confirm them.

1. **Visual coherence:** a region with a closed boundary that contrasts
   with its surroundings (a "thing", not "stuff" such as floor or wall).
   This is the learned proposer's cue, so it waits for section 5.
2. **Geometric separation:** a compact cluster of 3D points that rises
   off its supporting surface, with a depth discontinuity at its border.
3. **Persistence:** re-observed from several viewpoints, staying coherent
   in shape and position.
4. **Size:** within a configurable band.

Objects that move as a unit are a later refinement.

### Starting numbers

- **Size band:** about 5 cm to 1.5 m in the largest dimension. The lower
  end is at the limit of the camera: pale tape already reads 3 to 5 cm.
- **Association gate:** about 30 cm, plus appearance once embeddings
  exist. The review warns that a wide gate merges small objects that sit
  close together, so this is the number anchoring should let us shrink.
- **Promotion:** 5 sightings, from at least two viewpoints 0.5 m or 30°
  apart.
- **Best view:** the sharpest, most frontal, least occluded crop. It is
  sent to be described once, and again only if a much better view comes.

### The object record

- a stable id;
- its observations (section 3), from which position, uncertainty and
  approximate 3D extent are computed;
- first seen, last seen, sighting count, viewpoints;
- best crop or crops, and the mask;
- an image embedding; optionally a second one for telling one mug from a
  similar mug, which a text-matching embedding does poorly;
- optional caption and hint labels, neither authoritative;
- a status: candidate, confirmed, stale, removed.

Embeddings need a vector index; one that runs inside SQLite keeps the
store to a single file.

### Queries

- **Text:** embed the prompt, rank objects by similarity, return positions
  and crops.
- **Image:** "find things like this".
- **Spatial:** "what is in the kitchen?", once objects belong to rooms.
- **Display:** map markers labelled with the best match from a
  vocabulary that can be changed at any time without reprocessing.

### Change over time

- An object whose place is in view but which is not detected on K visits
  in a row becomes *stale*, then *removed*.
- A new detection near a stale object, with a matching embedding, is the
  same object having moved.

## 9. Open questions

- **Which small models.** Step 3 measures them; none is chosen.
- **The trajectory source for anchoring.** The Kilted `slam_toolbox`
  package has no pose-graph messages (checked on the robot 2026-12-08), so
  the saved posegraph is the likely source. The same question is
  `dome_nav` TF51.2.
- **How rooms join in.** `dome_nav` F48 finds rooms and doors offline;
  assigning an object to a room is small but crosses packages.
- **Where the code lands in DOME** once the prototypes pass: the camera
  node stays in `dome_vision`, the tracker in `dome_semantic` is rebuilt,
  and the shared proposer needs a home that `dome_nav` can use without
  depending on semantics.
- **Model licences** were not checked.

## 10. Where this came from

Worked out with the owner on 2026-12-08, after reading the architecture
review and the proposal. Roboflow's self-hosted server was considered and
dropped: it contacts Roboflow unless a paid offline mode is used.

## 11. The recording session: checklist

Written 2026-12-08 for the first session. The objects were already placed
that day; nothing else was done.

### What it is for

One recording that all six proofs of concept run on, with enough known
truth to score them: does geometry find the objects, does one object stay
one object after the map corrects itself, do "a soda can" and "a cup" pick
the right crops as well as today's detector, and does the final count
match the floor. The same drive is `dome_nav` TF51.1.

### Before driving: the ground-truth sheet

To about 3 cm is plenty; the map's cells are 5 cm.

1. **Number the objects** and write what each is ("3: red can, upright").
2. **Pick two walls that meet at a corner.** Tape-measure each object's
   distance to each of the two walls.
3. **Measure a few object-to-object distances,** above all any pair closer
   than half a metre. Close pairs are what a loose matching rule merges.
4. **Note each object's rough height.**
5. **Photograph the layout** from a doorway.
6. **Put a tape mark on the floor** for the start and finish.

Then move nothing until the recording is finished.

### The route

- **A circuit, not an out-and-back:** out through the door, round through
  the next space and back in, or all the way round a piece of furniture.
  Coming back into an area already mapped makes SLAM correct the map,
  which is what broke the old tracker (a can came back 0.36 m off).
- **See each object before and after the loop.** Not from the same spot: a
  different place is better, at 0.5 to 2 m.
- **Start and finish on the tape mark, facing the same way.** That is the
  only place that has to be exact; it measures drift.
- **Two laps if possible,** the second the other way round.
- **Slowly;** depth arrives at about 7 frames a second.
- **About 10 minutes.** A doorway and a second space make the anchoring
  test more convincing than one small room.
- **Battery only,** charger unplugged; note the pack voltage.

### What to run

Each `bl` command in its own terminal. `bl` started from a shell with no
terminal failed on 2026-12-08 ("Aborted!", then the node did not spawn),
so the owner starts the launches.

1. The base (drivers, battery):

```
bl dome2 base.launch.py
```

2. SLAM for teleop mapping, with a new map name:

```
bl dome_nav robot.launch.py --map_name <name>
```

3. The camera:

```
bl dome_vision_ros robot.launch.py --depth true
```

4. The recording. Check the names with `ros2 topic list` first.

```
ros2 bag record -o ~/bags/<name> --max-bag-duration 10 --storage-preset-profile zstd_fast --topics /oak/image_compressed /oak/depth /oak/camera_info /oak/detections_3d /scan /odom /tf /tf_static /map /telemetry/battery
```

5. A power log beside it: the 5 V level, `vcgencmd get_throttled`, and
   kernel undervoltage messages (`power_testing.md`).

After the first minute, stop and read the recording back once, to check
the depth images decode, before driving the full route. At the end, save
the map and check it has a `.pgm` (`dome_nav` I16), and keep the posegraph.

### What the dry run measured (2026-12-08, robot stationary)

| | Value |
|---|---|
| RGB | `/oak/image_compressed`, JPEG, 512 x 512, 10 Hz |
| Depth | `/oak/depth`, 16-bit, 1920 x 1080, 7 to 8 Hz, 31 MB/s raw |
| Recording, raw | 1.0 GB per 30 s; does not fit a session |
| Recording, `zstd_fast` | 47 MB per 30 s, about 2 GB per 20 minutes |
| 5 V, camera off | 5.20 V typical, 5.15 V minimum |
| 5 V, camera on and recording | 5.18 V typical, 5.13 V minimum |
| `throttled` | `0x0` throughout; no undervoltage events |
| Battery telemetry | 11.84 V (89%), 0.81 A, 9.6 W |

- **RGB and depth are not the same picture:** RGB is a centre crop, depth
  the full frame, and `/oak/camera_info` describes only the RGB image. The
  prototypes need the crop geometry to match them.
- **Not measured:** load and power with SLAM, the motors and teleop all
  running; whether the charger was plugged in during the dry run; whether
  the compressed depth decodes correctly.
