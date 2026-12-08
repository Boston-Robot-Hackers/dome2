# Design: open-ended object discovery

**Version:** 1

**Last edited:** 2026-12-08

Status: **agreed direction; nothing built, nothing filed as a feature.**
Prototypes come first, outside the DOME repos. No DOME code changes until
they pass.

Sources:

- `dome_architecture_review.md` (repo root, 2026-11-13): why
  `dome_semantic` has to change, and the path it proposes.
- *Open-Ended Object Discovery for a Mobile Robot* (draft, November 2026):
  the generic proposal. This note keeps its good ideas and replaces its
  build order and platform assumptions.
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

## 8. Open questions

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

## 9. Where this came from

Worked out with the owner on 2026-12-08, after reading the architecture
review and the proposal. Roboflow's self-hosted server was considered and
dropped: it contacts Roboflow unless a paid offline mode is used.
