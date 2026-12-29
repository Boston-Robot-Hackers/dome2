# F27 — A reference data set on GitHub

**Priority**: not set (only the user ranks; `stack/backlog-rank.md` is untouched)

**Date Created:** 2026-12-28

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: A small, chosen set of bags, telemetry and pictures is
kept on GitHub, so that any machine can fetch the same data and a result
measured on it can be measured again. Where nothing suitable exists, a
new recording is made for the purpose.

Filed in dome2, the lead repo, because the data serves several packages
(`dome_semantic`, `dome_nav`, `dome_vision`, `dome_telemetry`). Asked for
in a `dome_semantic` session.

## The user's words (2026-12-28)

"Add a feature to move some representative collections of images,
telemetry and bags into github so we have a reliable resource. If we
don't have anything appropriate we can create them."

## Why

- **The data is on one machine.** Bags are in `~/.dome/bags/` on the
  robot (28 entries, 10 GB), telemetry in `~/.dome/telemetry/` (33 MB),
  and the scored run folders in `dome_semantic/process/07-runs/`
  (gitignored, about 44 MB on 2026-12-29; `room2`'s is 2.6 MB). One failed SD card loses all of it.
- **Work stops when the data is elsewhere.** `dome_semantic` F42 was
  written on the Mac with "the recordings are on the office computer" as
  its first obstacle.
- **Results name recordings that others cannot get.** `disc3`, `hard01`,
  `room2` and `sun01` are named throughout the F38, F39 and F42 results.

## What goes in

A *set* is one recording and what belongs to it:

- **The bag**, as recorded.
- **The map** it was made on, from `~/.dome/slam_maps/`, where there is
  one.
- **The telemetry** of that run, where there is any.
- **The pictures and sheets**: crops, object lists and the user's scored
  sheet from the run folder.
- **A card**: what the recording is, the date, the room, the topics, what
  was placed in the room, what it is for, and which results used it.

**Representative, not everything.** Each set is there for a stated
purpose. The first candidates, to be settled with the user in TF27.1:

| Purpose | Candidates on the robot today |
|---|---|
| Discovery, scored | `disc3`, `hard01`, `room2` |
| Discovery, standing still | `sun01` |
| Exploration and mapping | `firstfloor3`, `upstairs` |
| Low obstacles | `low4` to `low7` |
| Can/cup detection | none known; perhaps to record |
| Telemetry of a whole run day | a day folder of `~/.dome/telemetry/` |

A purpose with no good recording gets a new one, recorded to a written
recipe so that it can be repeated.

## Where it lives

To be decided by the user in TF27.0. What is known:

- **Bags are already cut into files of about 10 MB** (`hard01` is 79
  files, 542 MB), so every file is far below GitHub's 100 MB limit for a
  file.
- **Putting them in a code repo is wrong**: every clone would carry
  them.
- **The proposal:** one new repo for data alone in the
  `Boston-Robot-Hackers` organisation, plain git, a folder a set. The
  alternatives, GitHub release files and Git LFS (not installed on the
  robot), are weighed in TF27.0 with GitHub's present limits looked up,
  not recalled.
- **The pictures are of the inside of the user's house.** Whether the
  data repo is public or private is the user's call.

## Fetching

One command fetches a named set to the place the tools already read
from (`~/.dome/bags/<name>` and so on), and checks each file against the
checksum on the set's card. A set already present and whole is not
fetched again.

## Out of scope

- A backup of everything in `~/.dome/`.
- Changing what `dm bag` records (F22).
- Tests in CI that run on the data; a later feature if wanted.
- Deleting anything on the robot. Nothing local is removed by this
  feature.

## The spec

`spec.md` does not mention recordings or where they are kept. TF27.6 adds
it.

## How to Demo

**Setup**: a machine other than the robot (the VM or the Mac), with
access to the data repo and none of the sets on it.

**Steps**:
1. Open the data repo's front page and read the list of sets.
2. Open the card of `room2`.
3. Run the fetch command for `room2`.
4. Run `ros2 bag info` on the fetched bag.
5. Replay it through discovery as `dome_semantic`'s `TF39-results.md`
   describes, and compare the scored sheet with the one in the set.

**Expected output**: the list names each set and its purpose; the card
says what `room2` is; the fetch ends with every checksum matching; the
bag reports the topics and length on the card; the replay gives the
sheet stored with the set.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
