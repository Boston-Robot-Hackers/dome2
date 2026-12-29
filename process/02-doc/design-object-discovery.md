# Design: open-ended object discovery

**Version:** 4

**Last edited:** 2026-12-18

Status: **agreed direction; filed as `dome_semantic` F38 on 2026-12-18, not approved;
nothing built.** Prototypes come first, outside the installed packages. No DOME code
changes until they pass.

- **The work is `dome_semantic` F38:**
  `dome_semantic/process/03-features/done/F38-open-ended-object-discovery.md`.
- **The steps and their status are TF38:**
  `dome_semantic/process/04-tasks/done/TF38-open-ended-object-discovery.md`.
- **This note is the design.** It says why and how; it does not track
  progress.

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
| Store | Pi | Observations, each relative to the robot with its time and odometry pose; objects recomputed from them. Format undecided |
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
  a recording (section 6, proof 4).
- **No Roboflow:** no account, no server connection, no fee. Open models,
  run locally. The only outside contact is the one-time download of model
  weights.
- **Offboard machine:** the Linux VM on the Mac, not native macOS. So the
  models run on the VM's CPU; the Mac's GPU is not reachable from a VM
  **[unverified on this VM]**.
- **Prototypes first:** plain Python, run on the VM, working offline on
  recordings. **Changed 2026-12-18:** they live in `prototypes/` in the
  `dome_semantic` repo, not in a separate scratch repo.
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

All offline, on one recording. Each has a question that can fail. **The
steps, their questions and their status are in TF38;** this is the list.

| Proof | Step | What it settles |
|---|---|---|
| 1. The recording | TF38.2 | The data is complete and the 5 V rail held |
| 2. Geometric proposer | TF38.4 | Geometry finds the placed objects, with few false candidates |
| 3. Model timing on the VM | TF38.5 | The small models are fast enough on a CPU, with no network |
| 4. Late labelling | TF38.6 | Text queries find cans and cups as well as the old detector: the cutover test |
| 5. Anchoring | TF38.7 | One can stays one cluster after the loop closes |
| 6. Association and promotion | TF38.8 | The object count matches the ground-truth sheet |

Only after proof 6 does anything go into DOME (TF38.10).

If proof 3 or 4 fails with small models on a CPU, there is no native-Mac
fallback: nothing runs on the Mac outside the VM (the user, 2026-12-19). The
choices are then the Pi, the camera's accelerator, or smaller models.

## 7. Power

The Pi and the camera's hub shared one 5 V rail, and the Pi browned out
below about 4.8 V (`power_testing.md`; `dome_vision` F69).

**The rail is fixed** (the owner, 2026-12-18). `dome_vision` F69 is still
open on paper.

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

Embeddings are searched by similarity. A room holds tens to a few hundred
objects, so comparing a query with every one of them is enough; an index
is needed only at a much larger scale.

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

- **Which small models.** Proof 3 measures them; none is chosen.
- **Settled 2026-12-18: the trajectory source for anchoring is the saved
  posegraph.** `dome_semantic/prototypes/posegraph_reader.py` reads the
  corrected pose of every key scan from it (`dome_semantic` TF38.7). It
  depends on the file layout of one `slam_toolbox` build. The same reader
  answers `dome_nav` TF51.2.
- **How rooms join in.** `dome_nav` F48 finds rooms and doors offline;
  assigning an object to a room is small but crosses packages.
- **Where the code lands in DOME** once the prototypes pass: the camera
  node stays in `dome_vision`, the tracker in `dome_semantic` is rebuilt,
  and the shared proposer needs a home that `dome_nav` can use without
  depending on semantics.
- **Model licences:** MobileSAM and SigLIP are both Apache-2.0 (checked
  2026-12-19, `dome_semantic` TF38.5).
- **The storage format** (changed 2026-12-19): SQLite was a starting value
  from the proposal, untested, and the prototypes do not need a store. The
  follow-on features choose: an append-only file of sightings, flushed as it
  goes, is the simpler option; SQLite earns its place only with many kinds
  of query or several writers.

### From the literature (2026-12-19)

Ten papers were read in part: abstract, introduction, and the passages on
segmentation, compute, association and clustering. They are kept locally in
`dome_semantic/papers/`, not in git. The design is UNION's mechanism (geometry
proposes, the camera crop is embedded) inside an OVI-MAP kind of system
(indoor, class-agnostic instances first, semantics from a few views). Neither
changed the design. Four ideas address weaknesses the prototypes found; none
is needed to close F38.

- **Cluster at several scales and choose by an objectness score** (UNIT,
  AutoInst). One 3 cm grid cannot keep a wall whole and also split off a can
  10 cm in front of it; at 1.5 m the can merges with the wall (`dome_semantic`
  TF38.4, and the `wall1` test in TF38.5). No extra model, so it costs little
  on the Pi. The first thing to try if objects against walls matter.
- **Cluster anchored points gathered over several frames** (UNION uses 15
  lidar scans). This would fill in thin or low objects seen in a few pixels a
  frame, such as the 6 cm ball promoted from one viewpoint.
- **Associate on overlap of the 3D points plus appearance similarity**
  (ConceptGraphs), instead of the distance between centres under a gate that
  grows with size. Needs the embeddings of step 5.
- **What counts as one object depends on the task** (Clio): one wire or the
  pile, one record sleeve or the row. Several of the unlisted objects in the
  recordings are of this kind. A question for the queries, not the proposer.

The systems that segment the colour image first (ConceptGraphs, Clio,
HOV-SG, RayFronts) all run on a GPU on every frame; even OVI-MAP finds SAM
on every frame too slow. On the Pi, MobileSAM takes 3.3 s a frame (TF38.5),
so colour describes what depth found and does not propose.

## 10. Where this came from

Worked out with the owner on 2026-12-08, after reading the architecture
review and the proposal. Roboflow's self-hosted server was considered and
dropped: it contacts Roboflow unless a paid offline mode is used.

## 11. The recording session: checklist

Written 2026-12-08 for the first session. The objects placed that day
have since moved (2026-12-18), so they are placed and measured again.

**Rewritten 2026-12-18 (`dome_semantic` TF38.1):** `dm slam` starts the
stack and one script records everything.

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

Each command in its own terminal, on the robot. The owner starts them.

1. Slam, Nav2 and the camera, with a new map name. Drive by teleop; set no
   goals.

```
dm slam MAP=<name>
```

2. The recording, one bag, until Ctrl-C. It goes to `~/.dome/bags/<name>`.
   The script stops at once if a topic is missing, and prints the
   `throttled` flag first.

```
~/ros2_ws/src/dome_semantic/prototypes/record_session.sh <name>
```

3. After Ctrl-C, power:

```
vcgencmd get_throttled
```

**The script records** `/oak/depth` (640x360), `/oak/depth_small` (160x90)
and its `camera_info`, `/oak/image/compressed`, `/oak/camera_info`,
`/oak/detections_3d`, `/scan`, `/odom`, `/imu/data`, `/tf`, `/tf_static`,
`/map` and `/telemetry/battery`.

- **`dm bag` is not used** (the owner, 2026-12-18): it records only the
  160x90 depth and leaves out three topics this work needs.
- **Nav2 runs during the drive,** because `dm slam` starts it.
- **Measured standing still (2026-12-18):** 61 MiB a minute, about 610 MiB
  for 10 minutes; no dropped camera frames; 11 W; 5 V minimum 5.14 V.
  Not measured while driving.

After the first minute, stop and have the recording read back once, before
driving the full route. At the end, save the map and check it has a `.pgm`
(`dome_nav` I16), and keep the posegraph.

### The dry run of 2026-12-18

Measured with the commands above, robot standing still. In full:
`dome_semantic/process/04-tasks/results/TF38-results.md`.

- **`/oak/depth_small` is 160x90,** a quarter of the 640x360 the camera
  sends as `/oak/depth`. `dm bag` records only the small one. A 5 cm object
  is about 3 pixels wide at 2 m.
- **43 MiB a minute,** about 430 MiB for a 10-minute session.
- **Depth and RGB decode,** arrive at 10 Hz and carry the same time stamps.
- **`throttled` stayed `0x0`.**
- **The second bag held only `/oak/detections_3d`;** `/oak/camera_info` and
  `/telemetry/battery` were missing.

### What the first dry run measured (2026-12-08, robot stationary; old topics)

| | Value |
|---|---|
| RGB | `/oak/image/compressed`, JPEG, 512 x 512, 10 Hz |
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
